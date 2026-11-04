# -*- coding: utf-8 -*-
"""OCR 服务 v2：RapidOCR + OpenCV 拍照预处理管线（针对手机拍纸质题）。

升级点（GitHub 主流方案：RapidOCR 引擎 + OpenCV 图像增强）：
  1) EXIF 方向矫正（手机竖拍/横拍自动摆正）
  2) 灰度 + CLAHE 对比度增强（改善阴影/逆光）
  3) 快速去噪（拍纸质印刷品的噪点）
  4) 自适应二值化备选通道，与原始图双通道择优（取行数/置信度更高者）
  5) 惰性加载引擎（首次调用初始化 ~1.5s，模型内置于 rapidocr 包）
"""
import re
import threading
from collections import OrderedDict
from pathlib import Path
from typing import Optional


class _LRUCache:
    """线程安全的小型 LRU（OCR 结果按图片 sha1 缓存，重复识别秒回）。"""
    def __init__(self, capacity: int = 30):
        self._data: OrderedDict = OrderedDict()
        self._cap = capacity
        self._lock = threading.Lock()

    def get(self, key: str):
        with self._lock:
            v = self._data.get(key)
            if v is not None:
                self._data.move_to_end(key)
            return v

    def set(self, key: str, value):
        with self._lock:
            self._data[key] = value
            self._data.move_to_end(key)
            if len(self._data) > self._cap:
                self._data.popitem(last=False)


class OCRService:
    def __init__(self):
        self._engine = None
        self._hand_engine = None  # PP-OCRv5 server：手写增强（慢但准）
        self._baidu = None        # 百度 OCR（可选，配置 Key 后优先）
        self._lock = threading.Lock()
        self._cache = _LRUCache(30)

    @staticmethod
    def _is_vertical_lines(lines: list) -> bool:
        """检测 OCR 行是否竖长(图片旋转了 90° 导致文字被竖排识别)。

        正常横排文字框是扁长(w>h)；旋转后变竖长(h>2w)。竖长框占比过半即判为旋转。
        """
        if not lines:
            return False
        tall = 0
        for l in lines:
            w = (l.get("x2") or 0) - (l.get("x1") or 0)
            h = (l.get("y2") or 0) - (l.get("y1") or 0)
            if w > 0 and h > w * 2:
                tall += 1
        return tall > len(lines) * 0.5

    @staticmethod
    def _rotate_image(image_path: str, angle: int) -> str:
        """旋转图片到临时文件，返回新路径（用于图片方向纠正）。"""
        import cv2
        import numpy as np
        import tempfile
        import os
        img = cv2.imdecode(np.fromfile(image_path, dtype=np.uint8), cv2.IMREAD_COLOR)
        if angle == 90:
            r = cv2.rotate(img, cv2.ROTATE_90_CLOCKWISE)
        else:
            r = cv2.rotate(img, cv2.ROTATE_90_COUNTERCLOCKWISE)
        tmp = os.path.join(tempfile.gettempdir(), "hermes-rot-" + os.urandom(4).hex() + ".jpg")
        cv2.imencode(".jpg", r)[1].tofile(tmp)
        return tmp

    _COMMON_WORDS = frozenset("the a an of to in and is are was were be been for on with as by at from that this it its he she his her they their we you i not no have has had will would can could should said who which what when where why how".split())

    @staticmethod
    def _readable_score(text: str) -> float:
        """文本可读性评分：常见英文词占比。倒置/乱码文字得分低。"""
        import re
        words = [w.lower() for w in re.findall(r"[A-Za-z]{2,}", text or "")]
        if not words:
            return 0.0
        return sum(1 for w in words if w in OCRService._COMMON_WORDS) / len(words)

    def _get_baidu(self):
        if self._baidu is None:
            from .baidu_ocr import BaiduOCR
            self._baidu = BaiduOCR()
        return self._baidu

    @staticmethod
    def sort_reading_order(lines: list) -> list:
        """阅读顺序排序：y 聚类成行（容差 16px），行内按 x，行间按 y。

        解决两栏排版的选择题选项（A/B 同行、C/D 下一行）被按 y 硬排导致 B 在 A 前的问题。
        """
        if len(lines) < 2:
            return list(lines)
        items = sorted(lines, key=lambda l: ((l.get("y") or 0), (l.get("x") or 0)))
        rows = []  # [{"y": 平均y, "lines": [...]}]
        for ln in items:
            y = ln.get("y") or 0
            for row in rows:
                if abs(row["y"] - y) < 16:
                    row["lines"].append(ln)
                    ys = [l.get("y") or 0 for l in row["lines"]]
                    row["y"] = sum(ys) / len(ys)
                    break
            else:
                rows.append({"y": y, "lines": [ln]})
        out = []
        for row in sorted(rows, key=lambda r: r["y"]):
            out.extend(sorted(row["lines"], key=lambda l: (l.get("x") or 0)))
        return out

    @staticmethod
    def _merge_by_pos(general: list, accurate: list) -> list:
        """标准版(结构完整) + 高精度版(单字准)按坐标对齐，用 accurate 文本替换 general 对应行。

        关键：accurate 常把选项标签拆丢(如 "B It is..." 只出 "It is...")，替换时保留
        general 行首的选项标签，避免 B/C/D 标签丢失导致拆题错乱。
        只替换 general 已有行的文本，不新增 accurate 多出的残字行(如 ngE / 1⑩)。
        """
        out = []
        for gl in general:
            gx, gy = gl.get("x"), gl.get("y")
            gtext = (gl.get("text") or "").strip()
            best = None
            for al in accurate:
                ax, ay = al.get("x"), al.get("y")
                if gx is not None and ax is not None and gy is not None and ay is not None:
                    if abs(gy - ay) < 14 and abs(gx - ax) < 80:
                        if best is None or abs(ay - gy) < abs(best.get("y", 0) - gy):
                            best = al
            gl = dict(gl)
            if best and (best.get("text") or "").strip():
                atext = best["text"].strip()
                # general 有选项标签而 accurate 没有 → 保留 general 的标签 + accurate 的内容
                # 标签必须带分隔符/空格(如 "B. "/"B ")，避免 "Cancer" 的 C 被误判为选项标签
                _TAG = r"^([A-D])(?:\s*[.、．,)]\s*|\s+)"
                gm = re.match(_TAG, gtext)
                am = re.match(_TAG, atext)
                if gm and not am:
                    atext = (gm.group(0).rstrip() + " " + atext).strip()
                gl["text"] = atext
            out.append(gl)
        return out

    def _get_engine(self):
        if self._engine is None:
            with self._lock:
                if self._engine is None:
                    from rapidocr import RapidOCR
                    self._engine = RapidOCR()
        return self._engine

    @staticmethod
    def _load_image(image_path: str):
        """PIL 打开 + EXIF 方向矫正 -> numpy(BGR)；失败返回 None。"""
        try:
            from PIL import Image, ImageOps
            import numpy as np
            img = Image.open(image_path)
            img = ImageOps.exif_transpose(img)
            if img.mode != "RGB":
                img = img.convert("RGB")
            arr = np.array(img)[:, :, ::-1]  # RGB -> BGR
            return arr
        except Exception:
            return None

    @staticmethod
    def _preprocess(img):
        """OpenCV 预处理：灰度 + CLAHE 增强 + 去噪 + 自适应二值化。"""
        try:
            import cv2
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            # 过大图先缩小到 ~2200px 宽，提速且不影响识别
            h, w = gray.shape[:2]
            if w > 2200:
                scale = 2200 / w
                gray = cv2.resize(gray, (int(w * scale), int(h * scale)),
                                  interpolation=cv2.INTER_AREA)
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
            enhanced = clahe.apply(gray)
            enhanced = cv2.fastNlMeansDenoising(enhanced, None, 10, 7, 21)
            binary = cv2.adaptiveThreshold(
                enhanced, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                cv2.THRESH_BINARY, 31, 15)
            return enhanced, binary
        except Exception:
            return None, None

    @staticmethod
    def _normalize_img(img):
        """尺寸归一：仅超大图(>2400px 宽)降采样到 ~2200px 提速；
        小图/正常图保持原样 —— 放大插值(INTER_CUBIC)会稀释低对比文字
        (水印叠加处), 反而丢题(实测 810px 图放大 2 倍后第 7 题整行丢失)。
        返回 (base, sx, sy)，sx/sy = 原图坐标 / base 坐标。"""
        import cv2
        h, w = img.shape[:2]
        sx = sy = 1.0
        if w > 2400:
            scale = 2200.0 / w
            base = cv2.resize(img, (int(w * scale), int(h * scale)),
                              interpolation=cv2.INTER_AREA)
            sx = sy = 1.0 / scale
        else:
            base = img
        return base, sx, sy

    @staticmethod
    def detect_underlines(img) -> list[dict]:
        """检测试卷填空题下划线（OpenCV 形态学 + 同行合并，对应专利方案）。

        返回原图坐标：[{x1,y1,x2,y2}]；用于①把空白/手写处从题干噪音里剔除
        ②前端显示“填空 N 处”③提示用户该题是填空题。
        """
        try:
            import cv2
            if isinstance(img, (str, Path)):
                bgr = OCRService._load_image(str(img))
                if bgr is None:
                    return []
            else:
                bgr = img
            base, sx, sy = OCRService._normalize_img(bgr)
            gray = cv2.cvtColor(base, cv2.COLOR_BGR2GRAY)
            thr = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                        cv2.THRESH_BINARY_INV, 31, 15)
            k = max(25, int(base.shape[1] * 0.02))
            kern = cv2.getStructuringElement(cv2.MORPH_RECT, (k, 1))
            morph = cv2.morphologyEx(thr, cv2.MORPH_OPEN, kern)
            contours, _ = cv2.findContours(morph, cv2.RETR_EXTERNAL,
                                           cv2.CHAIN_APPROX_SIMPLE)
            segs = []
            for c in contours:
                x, y, w, h = cv2.boundingRect(c)
                if w >= 28 and 1 <= h <= 12 and w >= h * 5:
                    segs.append([x, y, x + w, y + h])
            # 同行合并：手写笔迹会把一条下划线断成多段，按行合并成一条完整线
            segs.sort(key=lambda s: (s[1], s[0]))
            merged = []
            for s in segs:
                if merged and abs(s[1] - merged[-1][1]) <= 8 and s[0] <= merged[-1][2] + 60:
                    m = merged[-1]
                    m[2] = max(m[2], s[2])
                    m[3] = max(m[3], s[3])
                    m[1] = min(m[1], s[1])
                else:
                    merged.append(list(s))
            out = []
            bh, bw = base.shape[:2]
            for m in merged:
                if m[2] - m[0] < 50:
                    continue
                # 贴边的不算填空线（纸张边缘/扫描边界），排除
                if m[0] <= 3 or m[2] >= bw - 3 or m[1] <= 3 or m[3] >= bh - 3:
                    continue
                out.append({"x1": round(m[0] * sx), "y1": round(m[1] * sy),
                            "x2": round(m[2] * sx), "y2": round(m[3] * sy)})
            return out
        except Exception:
            return []

    @staticmethod
    def filter_noise(lines: list[dict], underlines: list[dict]) -> list[dict]:
        """剔除拍照卷面的 OCR 噪音行，保住题干完整：

        1) 左边距碎片：x2<45 且 <6 字符（真实卷面左侧边缘的残字，如 cle/ted/ite/ter/ng/ut）
        2) 骑在下划线上：中心落在下划线横带内且 <4 字符（手写答案/划线残片，如 BO）
        3) 长句/选项/题号不受影响（它们的 x 起点都在 70+，且与下划线无交叠）
        """
        out = []
        for ln in lines:
            t = (ln.get("text") or "").strip()
            if not t:
                continue
            drop = False
            x1, x2 = ln.get("x1"), ln.get("x2")
            if x1 is not None and x2 is not None:
                if x2 < 45 and len(t) < 6:
                    drop = True
                elif len(t) < 4:
                    cx = (x1 + x2) / 2
                    cy = (ln.get("y1", 0) + ln.get("y2", 0)) / 2
                    if any(u["x1"] - 10 <= cx <= u["x2"] + 10 and
                           u["y1"] - 10 <= cy <= u["y2"] + 10 for u in underlines):
                        drop = True
            if not drop:
                out.append(ln)
        return out

    @staticmethod
    def insert_underline_marks(lines: list[dict], underlines: list[dict]) -> list[dict]:
        """把检测到的下划线变成题干里的 ____（填空题空位可见）。

        规则：
        1) 只处理题干行：跳过选项行（A. which）和纯题号行（C)1. / (B)12.）
        2) 每条下划线只挂到“离它最近的一行”，避免重复出现两个 ____
        3) 下划线在线左侧 → 行首插 ____；右侧 → 行尾插；压住文字 → 按比例插行中
        """
        if not underlines:
            return lines

        def _is_option(t):
            return bool(re.match(r"^[A-D]\s*[.、．]", t))

        def _is_numline(t):
            return bool(re.fullmatch(r"[\W\d_()]*[A-D]?[\W\d_()]*", t))

        cand = []
        for n, ln in enumerate(lines):
            t = (ln.get("text") or "").strip()
            if not t or ln.get("x1") is None or ln.get("x2") is None:
                continue
            if _is_option(t) or _is_numline(t):
                continue
            cand.append((n, ln))
        if not cand:
            return lines

        out = [dict(l) for l in lines]
        for u in underlines:
            ucx = (u["x1"] + u["x2"]) / 2
            best = None
            for n, ln in cand:
                x1, x2 = ln["x1"], ln["x2"]
                y1, y2 = ln.get("y1", 0), ln.get("y2", 0)
                if not (u["y2"] > y1 - 8 and u["y1"] < y2 + 8):
                    continue
                if u["x2"] <= x1 - 80 or u["x1"] >= x2 + 80:
                    continue
                if x1 <= ucx <= x2:
                    dist = 0.0
                elif ucx < x1:
                    dist = x1 - ucx
                else:
                    dist = ucx - x2
                if best is None or dist < best[0]:
                    best = (dist, n, ln)
            if best is None:
                continue
            _, n, ln = best
            t = out[n]["text"]
            x1, x2 = ln["x1"], ln["x2"]
            width = x2 - x1
            if u["x2"] <= x1:
                t2 = "____ " + t
            elif u["x1"] >= x2:
                t2 = t + " ____"
            else:
                r0 = max(0.0, (u["x1"] - x1) / width)
                r1 = min(1.0, (u["x2"] - x1) / width)
                i = min(len(t) - 1, int(r0 * len(t)))
                j = min(len(t), max(i + 1, int(r1 * len(t))))
                if j <= i:
                    j = min(len(t), i + 1)
                t2 = t[:i] + "____" + t[j:]
            out[n]["text"] = re.sub(r"\s+", " ", t2).strip()
        return out

    @staticmethod
    def crop_questions(image_path: str, items: list[dict], out_dir,
                       prefix: str = "page") -> list[dict]:
        """按每题的 bbox 从整图智能截图，一张图一道题（作业帮式切题）。

        items: [{"no": 1, "bbox": {x1,y1,x2,y2}}, ...]
        返回: [{"no":1,"image_path":"uploads/wrongs/xxx.jpg","bbox":{...}}, ...]
        """
        try:
            import cv2
            import uuid as _uuid
            img = OCRService._load_image(image_path)
            if img is None:
                return []
            h, w = img.shape[:2]
            out_dir = Path(out_dir)
            out_dir.mkdir(parents=True, exist_ok=True)
            crops = []
            for it in items:
                bbox = it.get("bbox")
                if not bbox:
                    continue
                x1 = max(0, int(bbox["x1"]) - 14)
                y1 = max(0, int(bbox["y1"]) - 12)
                x2 = min(w, int(bbox["x2"]) + 14)
                y2 = min(h, int(bbox["y2"]) + 10)
                if x2 - x1 < 24 or y2 - y1 < 24:
                    continue
                crop = img[y1:y2, x1:x2]
                name = f"{prefix}_q{it.get('no') or 'x'}_{_uuid.uuid4().hex[:8]}.jpg"
                ok, buf = cv2.imencode(".jpg", crop, [cv2.IMWRITE_JPEG_QUALITY, 92])
                if ok:
                    # 用 Python 写文件（cv2.imwrite 在中文路径下会失败）
                    (out_dir / name).write_bytes(buf.tobytes())
                    crops.append({"no": it.get("no"),
                                  "image_path": f"uploads/wrongs/{name}",
                                  "bbox": {"x1": x1, "y1": y1, "x2": x2, "y2": y2}})
            return crops
        except Exception:
            return []

    @staticmethod
    def _to_result(res, scale_x: float = 1.0, scale_y: float = 1.0) -> dict:
        """RapidOCR 结果 -> 结构化行（保留坐标，供整页切题/下划线定位使用）。"""
        lines = []
        txts = getattr(res, "txts", None) or []
        scores = getattr(res, "scores", None) or []
        boxes = getattr(res, "boxes", None)
        boxes = list(boxes) if boxes is not None else []
        for i, t in enumerate(txts):
            t = (t or "").strip()
            if not t:
                continue
            if (re.fullmatch(r"[\W\d_]{1,4}", t) and not t.endswith((".", "。", "！", "？"))) or len(t) < 2:
                continue
            cy = cx = None
            x1 = y1 = x2 = y2 = None
            if i < len(boxes):
                pts = boxes[i]
                ys = [pt[1] for pt in pts]
                xs = [pt[0] for pt in pts]
                cy = sum(ys) / len(ys)
                cx = sum(xs) / len(xs)
                x1, y1 = min(xs), min(ys)
                x2, y2 = max(xs), max(ys)
            s = scores[i] if i < len(scores) else None
            if scale_x != 1.0 or scale_y != 1.0:
                cx = cx * scale_x if cx is not None else None
                cy = cy * scale_y if cy is not None else None
                if x1 is not None:
                    x1, y1 = x1 * scale_x, y1 * scale_y
                    x2, y2 = x2 * scale_x, y2 * scale_y
            lines.append({"text": t.strip(),
                          "score": round(float(s), 3) if s is not None else 0.0,
                          "x": round(float(cx), 1) if cx is not None else None,
                          "y": round(float(cy), 1) if cy is not None else None,
                          "x1": int(x1) if x1 is not None else None,
                          "y1": int(y1) if y1 is not None else None,
                          "x2": int(x2) if x2 is not None else None,
                          "y2": int(y2) if y2 is not None else None})
        if not lines:
            return {"text": "", "confidence": 0.0, "lines": [], "error": "no_text"}
        # 左边距残字（扫描/手写碎片，如 cle/ted/as/ng）先剔除，避免它们把同一行拆成两组
        lines = [l for l in lines
                 if not (l.get("x2") is not None and l["x2"] < 45 and len(l["text"]) < 6)]
        if not lines:
            return {"text": "", "confidence": 0.0, "lines": [], "error": "no_text"}
        # 阅读顺序排序：按 y 升序 + 容差成行（抗旋转），行内按 x
        lines.sort(key=lambda l: (l["y"] or 0))
        groups = []
        for l in lines:
            if groups and abs((l["y"] or 0) - groups[-1]["cy"]) <= 18:
                groups[-1]["items"].append(l)
            else:
                groups.append({"cy": l["y"] or 0, "items": [l]})
        ordered = []
        for g in groups:
            g["items"].sort(key=lambda it: it["x"] or 0)
            ordered.extend(g["items"])
        lines = ordered
        text = "\n".join(l["text"] for l in lines)
        conf = round(sum(l["score"] for l in lines) / len(lines), 3)
        return {"text": text, "confidence": conf, "lines": lines, "error": None}

    @staticmethod
    def _better(a: dict, b: dict) -> dict:
        """择优：优先有文字，其次行数多/置信度高。"""
        if not a.get("text"):
            return b
        if not b.get("text"):
            return a
        if len(a["lines"]) != len(b["lines"]):
            return a if len(a["lines"]) > len(b["lines"]) else b
        return a if a["confidence"] >= b["confidence"] else b

    @staticmethod
    def _file_digest(image_path: str) -> str:
        """图片内容 sha1，用于识别结果缓存（同一张图不重复跑引擎）。"""
        try:
            import hashlib
            h = hashlib.sha1()
            with open(image_path, "rb") as f:
                for chunk in iter(lambda: f.read(65536), b""):
                    h.update(chunk)
            return h.hexdigest()
        except Exception:
            return ""

    def warm(self) -> bool:
        """后台预热引擎：模型加载后首次拍照不用等初始化。"""
        try:
            self._get_engine()
            return True
        except Exception:
            return False

    def _get_hand_engine(self):
        """PP-OCRv5 server 识别引擎（中英手写体能力最强，速度慢 ~1分钟/页）。"""
        if self._hand_engine is None:
            with self._lock:
                if self._hand_engine is None:
                    from rapidocr import LangRec, ModelType, OCRVersion, RapidOCR
                    self._hand_engine = RapidOCR(params={
                        "Rec.ocr_version": OCRVersion.PPOCRV5,
                        "Rec.model_type": ModelType.SERVER,
                        "Rec.lang_type": LangRec.CH,
                        "Global.text_score": 0.35,
                    })
        return self._hand_engine

    def recognize_handwritten(self, image_path: str) -> dict:
        """手写增强识别：PP-OCRv5 server 整页重识别（约 1 分钟），
        用于补出 v6 小模型漏掉的手写作答标记（如 (B)2./()6. 里的 D）。"""
        try:
            engine = self._get_hand_engine()
            img = self._load_image(image_path)
            if img is None:
                return {"text": "", "confidence": 0.0, "lines": [], "error": "ocr_failed"}
            base, sx, sy = self._normalize_img(img)
            return self._to_result(engine(base), sx, sy)
        except Exception:
            return {"text": "", "confidence": 0.0, "lines": [], "error": "ocr_failed"}

    def fill_missing_options(self, image_path: str, questions: list[dict]) -> list[dict]:
        """水印遮挡导致选项识别不全的题：裁剪其选项区(本题框下方~下一题框之间)单独重 OCR 补选项。

        整图 OCR 时检测网络在水印区失效(框不出弱对比文字)，但聚焦裁剪后能读出
        (实测第 8 题被水印遮住的 C/D 由此恢复)。
        只补缺失字母，不覆盖已有选项。
        """
        try:
            import cv2
            img = self._load_image(image_path)
            if img is None or not questions:
                return questions
            h = img.shape[0]
            engine = self._get_engine()
            for i, q in enumerate(questions):
                opts = q.get("options") or {}
                if len(opts) >= 4:
                    continue
                bbox = q.get("bbox")
                if not bbox:
                    continue
                y1 = int(bbox.get("y2", 0)) - 10
                if i + 1 < len(questions) and questions[i + 1].get("bbox"):
                    y2 = int(questions[i + 1]["bbox"].get("y1", h)) + 8
                else:
                    y2 = min(h, int(bbox.get("y2", 0)) + 90)
                if y2 - y1 < 14:
                    continue
                crop = img[max(0, y1):min(h, y2), :, :]
                res = self._to_result(engine(crop), 1.0, 1.0)
                self._absorb_options(q, res.get("lines") or [])
            return questions
        except Exception:
            return questions

    @staticmethod
    def _absorb_options(q: dict, lines: list[dict]) -> None:
        """把裁剪区重 OCR 得到的选项行补进 q["options"]（只补缺失字母，不覆盖）。"""
        try:
            from .question_parser import _OPT_LINE_RE, _split_option_line
            opts = q.get("options") or {}
            for ln in lines:
                t = (ln.get("text") or "").strip()
                if not t:
                    continue
                # 规范化行首无点选项(OCR 丢点): "C It is..." -> "C. It is..."
                t2 = re.sub(r"^\s*([A-D])\s+(?=[A-Za-z0-9])", r"\1. ", t, count=1)
                pairs = _split_option_line(t2) if len(t2) < 90 else []
                if pairs:
                    for letter, seg in pairs:
                        if seg and letter not in opts:
                            opts[letter] = seg
                    continue
                m = _OPT_LINE_RE.match(t)
                if m:
                    letter = m.group(1)
                    seg = t[m.end():].strip()
                    if seg and letter not in opts:
                        opts[letter] = seg
            q["options"] = opts
        except Exception:
            pass

    def recognize(self, image_path: str) -> dict:
        try:
            digest = self._file_digest(image_path)
            if digest:
                hit = self._cache.get(digest)
                if hit is not None:
                    return hit
            # 百度 OCR 优先（更强，尤其水印/低对比文字）：标准版取结构 + 高精度版取文字精度，按坐标合并
            baidu = self._get_baidu()
            if baidu.available():
                try:
                    g = baidu.recognize(image_path)                  # 标准版：版面结构完整
                    # 图片方向纠正：OCR 行竖长(旋转 90°) → 旋转 90/270 重试，选可读性高的
                    if self._is_vertical_lines(g.get("lines") or []):
                        best = None
                        best_score = 0.3
                        for rot in (90, 270):
                            try:
                                tmp = self._rotate_image(image_path, rot)
                                g2 = baidu.recognize(tmp)
                                txt = "\n".join((l.get("text") or "") for l in (g2.get("lines") or []))
                                sc = self._readable_score(txt)
                                if sc > best_score:
                                    best_score = sc
                                    best = (g2, tmp)
                            except Exception:
                                continue
                        if best:
                            g, image_path = best
                    a = baidu.recognize(image_path, accurate=True)   # 高精度版：单字更准
                    gl = g.get("lines") or []
                    if gl:
                        merged = self._merge_by_pos(gl, a.get("lines") or [])
                        res = {"text": "\n".join(l["text"] for l in merged),
                               "confidence": g.get("confidence", 1.0), "lines": merged}
                        if digest:
                            self._cache.set(digest, res)
                        return res
                except Exception:
                    pass
            engine = self._get_engine()
            img = self._load_image(image_path)
            if img is None:
                res = self._to_result(engine(image_path))
            else:
                from concurrent.futures import ThreadPoolExecutor
                base, sx, sy = self._normalize_img(img)
                enhanced, binary = self._preprocess(base)
                # 快通：清晰图先只跑 1 次（原始/归一图），内容丰富且置信度够高就直接返回
                best = self._to_result(engine(base), sx, sy)
                n_lines = len(best.get("lines") or [])
                if not (n_lines >= 8 and best.get("confidence", 0) >= 0.8) and enhanced is not None:
                    # 内容少或置信度低：并行补跑增强版择优（onnxruntime Run 线程安全）
                    try:
                        with ThreadPoolExecutor(max_workers=2) as ex:
                            fut = ex.submit(lambda: self._to_result(engine(enhanced), sx, sy))
                            extra = fut.result(timeout=30)
                    except Exception:
                        extra = self._to_result(engine(enhanced), sx, sy)
                    best = self._better(best, extra)
                if binary is not None and not best.get("text"):
                    best = self._better(best, self._to_result(engine(binary), sx, sy))
                res = best
            if digest:
                self._cache.set(digest, res)
            return res
        except Exception:
            return {"text": "", "confidence": 0.0, "lines": [], "error": "ocr_failed"}
            return {"text": "", "confidence": 0.0, "lines": [], "error": "ocr_failed"}

# -*- coding: utf-8 -*-
"""作业帮式拍题解析 v3：逐行分段（题号行/选项行/题干行），抗 OCR 乱序与括号缺失。

关键修复（针对真实整面卷子 12 题只识别 9 道的问题）：
1) 选项标记只认 A. / A、 / A．，绝不把 "(C)1." "C)1." "( B )3." 里的字母当选项
2) 题号行兼容括号丢失/空格/多余括号："C)1." "( B )3." "() )6." "D11." 都能切出新题
3) 选项块之后出现英文长句 → 视为下一题题干（救回第 5 题这种空括号没被 OCR 的题）
4) 题干先于题号出现时（OCR 乱序，如第 12 题）→ 题号挂到已有题干上
"""
import json
import logging
import re

logger = logging.getLogger(__name__)
import threading
from pathlib import Path

_DATA = Path(__file__).resolve().parent.parent / "data"
_lock = threading.Lock()
_cache = None

# 选项标记：字母 A-D + . 、 ． （不含 ")"，避免把作答标记当选项）
OPT_SEP = r"([A-D])\s*[.、．]\s*"
OPT_RE = re.compile(r"(?:^|\s)" + OPT_SEP)
# 行首选项标记：额外容忍逗号（如 "B, acrophobia"，源文档里 B 后是逗号）
_OPT_LINE_RE = re.compile(r"^\s*([A-D])\s*[.、．,)]\s*")  # 行首选项：要求点/逗号/闭括号分隔
# 无点选项(OCR 丢点, 如 "C deserves" / "B It is")——仅用于行首检测, 不参与 _split_option_line 的同行切分
_OPT_LINE_LOOSE_RE = re.compile(r"^\s*([A-D])\s+(?=\S)")
# 七选五选项池 A-G（及更多字母）
_OPT_ANY_SPLIT = r"([A-Z])\s*[.、．,]\s*"
# 题号行：容忍缺失/多余括号与空格，如 C)1. ( B )3. () )6. D11. (C)1. 21.
QSTART_RE = re.compile(r"^\s*\(*[^0-9A-Za-z]*?([A-D])?[^0-9A-Za-z]*?(\d{1,3})\s*[.、．)）]\s*")
# 作答标记：括号里的字母，如 (C) (B)
MARK_RE = re.compile(r"\(([A-D])\)")


def _normalize(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def _bank():
    global _cache
    with _lock:
        if _cache is None:
            items = []
            try:
                g = json.loads((_DATA / "grammar_bank.json").read_text(encoding="utf-8"))
                for q in g["questions"]:
                    items.append({
                        "q": q.get("question", ""), "opts": q.get("options", {}),
                        "ans": q.get("answer", ""), "expl": q.get("explanation", ""),
                        "cat": q.get("category", ""), "src": "语法题库",
                    })
            except Exception:
                logger.debug("语法题库项解析跳过", exc_info=True)
            try:
                e = json.loads((_DATA / "exam_bank.json").read_text(encoding="utf-8"))
                for paper in e:
                    for sec in paper.get("sections", []):
                        for q in sec.get("questions", []):
                            if q.get("options") and q.get("answer"):
                                items.append({
                                    "q": q.get("question", ""), "opts": q.get("options", {}),
                                    "ans": q.get("answer", ""), "expl": "",
                                    "cat": sec.get("type", "真题"),
                                    "src": f"{paper.get('year')}年{paper.get('province')}真题·{sec.get('type')}",
                                })
            except Exception:
                logger.debug("真题项解析跳过", exc_info=True)
            _cache = items
        return _cache


def _looks_like_stem(s: str) -> bool:
    """判断一行是不是新题干的特征：>=4 个英文词，或 >=6 个汉字。"""
    en = re.findall(r"[A-Za-z]+", s)
    if len(en) >= 4:
        return True
    if len(re.findall(r"[\u4e00-\u9fff]", s)) >= 6:
        return True
    return False


# 常见 2-3 字母英语单词白名单：尾部清理只删“真残片”，绝不误删 is/as/the 这类真实词尾
_COMMON_SHORT = set("""a an as at be by do go he hi if in is it me my no of on or so to up us we am ok oh
the and for but not you are was all can her him his how its may new now old our out see she two who why yet one any day get had has let man off put run set too use way ask big boy did end few got lot men own say sit ten try act add age ago air art bad bar bed bit box bus buy car cat cup cut dad dog dry ear eat egg end eye far fat fee fit fly fun gas gun got had hat her him his hit hot how ice ill job joy key kid lay leg let lie lip lot low mad man map may men mix mom mud new nor not now odd off oil old one our out own pay pen per pie pin pit pop pot put rag red rid rod row rub sad say sea see set she shy sit six sky sun tax ten tie tin tip toe top toy try two use van war was way wet who why win yes yet you zoo""".split())


def _strip_tail_frag(s: str) -> str:
    """去掉尾部 1-3 字母残片（cle/ted/BO），但白名单内的真实词（is/as/the）保留。"""
    m = re.search(r"\s+([A-Za-z]{1,3})$", s)
    if m and m.group(1).lower() not in _COMMON_SHORT:
        return s[:m.start()].rstrip()
    return s


def _clean_tail(s: str) -> str:
    """去掉 OCR 尾部碎片：连续页码数字 / 1-3 字母残片（真实短词保留）/ 逗号分隔符。"""
    s = re.sub(r"(?:\s+\d{1,3})+$", "", s)
    s = _strip_tail_frag(s)
    s = re.sub(r"[,，、;；]+\s*$", "", s).rstrip()
    return re.sub(r"\s+", " ", s).strip()


def _strip_noise(s: str) -> str:
    """题干清理：去题号前缀 + 尾部碎片。"""
    s = QSTART_RE.sub("", s, count=1)
    s = re.sub(r"\s+", " ", s).strip()
    s = re.sub(r"(?:\s+\d{1,3})+$", "", s)
    s = _strip_tail_frag(s)
    return s.strip()


def parse_question(text: str) -> dict:
    """单题 OCR 文本 -> {question, options, marked_answers}（兼容旧调用）。"""
    text = (text or "").strip()
    if not text:
        return {"question": "", "options": {}, "marked_answers": []}
    marked = [m.group(1).upper() for m in MARK_RE.finditer(text)]
    m = OPT_RE.search(text)
    if not m:
        return {"question": _strip_noise(text), "options": {}, "marked_answers": marked}
    start = m.start()
    question = _strip_noise(text[:start])
    body = text[start:]
    parts = re.split(OPT_RE, body)
    options = {}
    i = 1
    while i + 1 < len(parts):
        letter = parts[i].upper()
        opt = _clean_tail(parts[i + 1])
        if letter in "ABCD" and opt:
            options[letter] = opt
        i += 2
    return {"question": question, "options": options, "marked_answers": marked}


def split_questions(text: str) -> list[dict]:
    """整面卷子（纯文本）-> 多道题（逐行分段，抗 OCR 乱序/括号缺失/空括号题）。
    若开头存在共享材料（阅读/完形原文），提取为 context 挂在返回结果的每道题上。"""
    lines = [{"text": ln.strip()} for ln in (text or "").splitlines() if ln.strip()]
    out = _split(lines)
    ctx = _extract_context([ln["text"] for ln in lines])
    if ctx:
        for it in out:
            it["context"] = ctx
    return out


def split_questions_geo(lines: list[dict]) -> list[dict]:
    """整面卷子（OCR 行，带 x/y/x1/y1/x2/y2 坐标）-> 多道题 + 每题的包围盒 bbox。

    bbox 用于“作业帮式”整页智能截图：把每一题的题干+选项区域从整图里裁出来，
    每道题一张题图，不再 12 题共用一张大图。
    """
    out = _split(lines)
    # OCR 漏识别题号时按顺序补号(如第 7 题整行题干被水印吃掉、第 10 题的 "10 What" 缺点)
    # —— 不补的话前端会显示"无题号", 用户还得手动对号
    _last = 0
    for it in out:
        if it.get("no"):
            _last = it["no"]
        else:
            _last += 1
            it["no"] = _last
            # 题号没被识别成"题号行"时(如 "10 What can we learn..." 缺点、百度把 "10" 认成 "0"),
            # 题干开头会残留 "10 " / "0 " → 去掉
            _q = (it.get("question") or "").strip()
            _m = re.match(r"^\d{1,3}\s*[.、．)）]?\s*", _q)
            if _m:
                it["question"] = _q[_m.end():].strip()
    ctx = _extract_context([(ln.get("text") or "").strip() for ln in (lines or []) if (ln.get("text") or "").strip()])
    if ctx:
        for it in out:
            it["context"] = ctx
    return out


def _join_context(lines: list[str]) -> str:
    """保留段落：短行按句子边界合并成段，段落间用\n 分隔（不再一块）。"""
    if not lines:
        return ""
    out, buf = [], []
    for ln in lines:
        s = (ln or "").strip()
        if not s:
            continue
        buf.append(s)
        joined = " ".join(buf)
        # 行尾是句子终止符且累计足够长，或累计过长 → 断段
        if len(joined) >= 110 or (re.search(r"[.!?。！？]\s*$", s) and len(joined) >= 60):
            out.append(joined)
            buf = []
    if buf:
        out.append(" ".join(buf))
    return "\n".join(out)


def _extract_context(lines: list[str]) -> str:
    """提取拍照整页中的“大题干/共享材料”：
    - 若第一道题号前有 >=2 行的英文/中文段落（非题号/选项行），视为材料；
    - 材料通常以完整句子开头，含多个词。
    返回材料文本（保留换行），没有则返回空串。
    """
    if not lines:
        return ""
    # 找第一道题号行的位置（题干行）
    first_q_idx = None
    for i, ln in enumerate(lines):
        if QSTART_RE.match(ln):
            first_q_idx = i
            break
    if first_q_idx is None or first_q_idx < 2:
        return ""
    # 材料 = 第一个题号之前的内容，过滤选项行/作答标记行/页码
    ctx_lines = []
    for ln in lines[:first_q_idx]:
        s = ln.strip()
        if not s:
            continue
        if re.match(r"^" + OPT_SEP, s):          # 选项行（A. xxx）
            continue
        if re.match(r"^[\(（]?[A-D][\)）]?$", s): # 作答标记
            continue
        if re.match(r"^\d{1,3}$", s):            # 页码
            continue
        # 短残片不要（<3 字符且非英文词）
        if len(s) < 3:
            continue
        ctx_lines.append(s)
    ctx = _join_context(ctx_lines)
    if len(ctx) < 20:
        return ""
    return ctx


def _line_bbox(ln: dict) -> dict | None:
    """从 OCR 行取包围盒；只有中心点 x/y 时按单点退化处理。"""
    x1 = ln.get("x1")
    y1 = ln.get("y1")
    x2 = ln.get("x2")
    y2 = ln.get("y2")
    if x1 is None or y1 is None or x2 is None or y2 is None:
        x, y = ln.get("x"), ln.get("y")
        if x is None or y is None:
            return None
        return {"x1": float(x), "y1": float(y), "x2": float(x) + 1, "y2": float(y) + 1}
    return {"x1": float(x1), "y1": float(y1), "x2": float(x2), "y2": float(y2)}


def _union_bbox(cur: dict, ln: dict) -> None:
    bbox = _line_bbox(ln)
    if bbox is None:
        return
    b = cur.get("bbox")
    if b is None:
        cur["bbox"] = dict(bbox)
        return
    b["x1"] = min(b["x1"], bbox["x1"])
    b["y1"] = min(b["y1"], bbox["y1"])
    b["x2"] = max(b["x2"], bbox["x2"])
    b["y2"] = max(b["y2"], bbox["y2"])




def _split_option_line(line: str) -> list[tuple[str, str]]:
    """拆选项行 → [(letter, value), ...]。

    支持 A. x B. y、B, y（逗号）；当严格切出的字母不连续（如 A,B,D 缺 C）
    时，在值里补回漏分隔符的选项（如 'predominantly C practically'）。
    正常四选项行不触发补漏，避免误拆。
    """
    parts = re.split(_OPT_LINE_RE.pattern[1:], line)
    if len(parts) < 3:
        return []
    strict_letters = [parts[i].upper() for i in range(1, len(parts) - 1, 2)]
    needs_fix = strict_letters != [chr(ord("A") + i) for i in range(len(strict_letters))]
    out: list[tuple[str, str]] = []
    exp = 0  # 期望字母下标 0=A 1=B 2=C 3=D
    for i in range(1, len(parts) - 1, 2):
        letter = parts[i].upper()
        val = parts[i + 1]
        if needs_fix:
            while True:
                m = re.search(r"(?<![A-Za-z])([A-D])\s+(?=[A-Za-z])", val)
                nxt = "ABCD"[exp + 1] if exp + 1 < 4 else None
                if not (m and nxt and m.group(1).upper() == nxt):
                    break
                head = val[:m.start()].strip()
                if not head:
                    break  # 值本身以单字母开头（如 "B and C"），不拆
                out.append((letter, head))
                letter = m.group(1).upper()
                val = val[m.end():]
                exp += 1
        out.append((letter, re.sub(r"[,，、;；]+\s*$", "", val).strip()))
        exp += 1
    return out


def _split(items: list[dict]) -> list[dict]:
    """逐行分段：兼容纯文本行（无坐标）与带坐标的 OCR 行。"""
    lines = []
    for ln in items:
        text = (ln.get("text") or "").strip() if isinstance(ln, dict) else str(ln).strip()
        if not text:
            continue
        lines.append({"text": text, "ln": ln if isinstance(ln, dict) else None})
    if not lines:
        return []
    questions = []
    cur = None  # {"no","marked","stem":[],"opts":{letter:[...]},"bbox":...}
    pending_ctx: list[str] = []   # 首题前的共享材料（阅读/完形原文）
    seen_question = False          # 是否已进入第一道题

    def flush():
        nonlocal cur
        if cur is not None:
            questions.append(cur)
        cur = None

    def new_q():
        nonlocal cur
        cur = {"no": None, "marked": None, "stem": [], "opts": {}, "bbox": None}

    def add_opt(letter, seg, ln):
        nonlocal cur
        if cur is None:
            new_q()
        # 已经出现过选项 A，又来了一个 A → 这是下一道题。
        # 旧逻辑要求"集齐 4 个选项"才切，但 OCR 常漏掉某题的 A 选项
        # （例：第 6 题的 "A. her" 被识别成 "Aher"）→ 只有 B/C/D，
        # 于是下一题的 A 被误并进上一题，整道题丢失（2026-10 用户报「5 道只识别 4 道」）
        if letter == "A" and "A" in cur["opts"]:
            flush()
            new_q()
        cur["opts"].setdefault(letter, []).append(seg)
        if ln is not None:
            _union_bbox(cur, ln)

    for it in lines:
        ln, line = it["text"], it["ln"]
        qm = QSTART_RE.match(ln)
        if qm:
            no = int(qm.group(2))
            letter = (qm.group(1) or "").upper()
            rest = ln[qm.end():].strip()   # 题号同行剩余的题干（如 “()7. The reason why...”）
            seen_question = True
            if cur is not None and cur["no"] is None and not cur["opts"] and cur["stem"] \
                    and _looks_like_stem(" ".join(cur["stem"])):
                # 题干先于题号出现（OCR 乱序）→ 把题号挂到当前题干上
                cur["no"] = no
                cur["marked"] = letter or None
                if rest:
                    cur["stem"].append(rest)
                if line is not None:
                    _union_bbox(cur, line)
                continue
            flush()
            cur = {"no": no, "marked": letter or None,
                   "stem": [rest] if rest else [], "opts": {}, "bbox": None}
            if line is not None:
                _union_bbox(cur, line)
            continue
        # 选项行（含同行多选项：A. x B. y C. z D. w；容忍 B, 逗号写法）
        om = _OPT_LINE_RE.match(ln)
        if not om and cur is not None:
            # 无点选项(OCR 丢点): "C deserves" / "B It is" —— 长度护栏避免误吞长正文
            _loose = _OPT_LINE_LOOSE_RE.match(ln)
            if _loose and _loose.group(1) not in cur.get("opts", {}):
                _seg = ln[_loose.end():].strip()
                if 2 <= len(_seg) <= 80:
                    add_opt(_loose.group(1), _seg, line)
                    continue
            # 粘连选项: "Aher 10th book"(OCR 丢点+空格)
            _glued = re.match(r"^([A-D])([a-z][^\n]{2,})$", ln)
            if _glued and _glued.group(1) not in cur["opts"]:
                add_opt(_glued.group(1), _glued.group(2).strip(), line)
                continue
        if om:
            for letter, seg in _split_option_line(ln):
                add_opt(letter, seg, line)
            continue
        # 普通行
        if not seen_question:
            # 首题前：长文本 → 共享材料（pending_ctx）；短行/选项行跳过
            if re.match(r"^" + OPT_SEP, ln) or re.match(r"^\d{1,3}$", ln):
                continue
            if _looks_like_stem(ln):
                pending_ctx.append(ln)
            continue
        if cur is None:
            new_q()
        if cur["opts"] and len(cur["opts"]) >= 4 and _looks_like_stem(ln):
            # 4 个选项之后出现长句 → 下一道题的题干（救回空括号没被 OCR 的题）
            flush()
            new_q()
            cur["stem"].append(ln)
            if line is not None:
                _union_bbox(cur, line)
        elif cur["opts"]:
            last = max(cur["opts"])
            cur["opts"][last].append(ln)
            if line is not None:
                _union_bbox(cur, line)
        else:
            cur["stem"].append(ln)
            if line is not None:
                _union_bbox(cur, line)
    flush()

    shared_ctx = " ".join(pending_ctx).strip() if pending_ctx else ""
    out = []
    for q in questions:
        stem = _strip_noise(" ".join(q["stem"]))
        opts = {}
        for k, v in q["opts"].items():
            t = _clean_tail(" ".join(v))
            if t:
                opts[k] = t
        if not (stem or opts):
            continue
        if not opts and not _looks_like_stem(stem):
            continue
        marked = [q["marked"]] if q["marked"] else []
        item = {"no": q["no"], "question": stem, "options": opts,
                "marked_answers": marked}
        if shared_ctx and len(shared_ctx) >= 20:
            item["context"] = shared_ctx
        if q.get("bbox") is not None:
            item["bbox"] = q["bbox"]
        out.append(item)
    # 纯文章片段（无题号，如拍到了阅读文章的开头但题目在另一张图）：
    # 返回一个空题承载 context，供多图合并时拼接完整文章。
    if not out and shared_ctx:
        out.append({"no": None, "question": "", "options": {},
                    "marked_answers": [], "context": shared_ctx})
    return out




_DOC_SECTION_RE = re.compile(
    r"^\s*(?:[一二三四五六七八九十\d]+[、.．]\s*)?"
    r"(Passage\s*\d*|Reading\s*Comprehension|阅读\s*理解|完形填空|Cloze|单项选择|选择题|"
    r"翻译[（(]?[^）)]*[)）]?|写作|选词填空|七选五|Text\s*\d*|Section\s*\w*)"
    r"(?:[\s\u3000:：].*)?$",
    re.I,
)
# 行中嵌入的小节标题（源文档把 "Passage 2"/"七选五"/"四、翻译" 接在上一行选项后面）
_EMBED_EN_RE = re.compile(r"([.。!！?？;；:：]\s*)(Passage\s*\d+|Text\s*\d+|Section\s*\w+)(?=[\s\u3000]|$)")
_EMBED_CN_RE = re.compile(r"((?:^|[\s\u3000]))((?:[一二三四五六七八九十\d]+[、.．]\s*)?(?:七选五|阅读理解|完形填空|选词填空|单项选择|选择题|写作|翻译))(?=[\s\u3000]|$)")
# 这些小节里，题号/选项前的长文 = 大题干/材料（context）
_PASSAGE_KINDS = ("阅读理解", "Passage", "Reading", "完形", "Cloze", "Text", "选词填空", "七选五")
# 翻译小节：编号/整句都算一道题（无选项，走自评）
_TRANSLATE_KINDS = ("翻译",)
# 完形：文章内嵌编号空格，选项在文后统一按 A-D 顺序排
_CLOZE_KINDS = ("完形", "Cloze")


def _split_embedded_sections(lines: list[str]) -> list[str]:
    """把行中嵌入的小节标题拆成独立行。

    源文档常见：上一行选项末尾直接接下一节标题，例如
      "D. ... health. Passage 2"
      "D. ... a rare chance 七选五 Comfort someone who is crying"
      "四、翻译 他希望自己当时参加了那个会议。____"
    保留行首 \u3000 段首标记（供阅读段落缩进显示）。
    """
    out = []
    for ln in lines:
        line = _clean_doc_line(ln)
        if not line:
            continue
        # 拆出段首标记，在正文里找嵌入标题，位置再换算回原串
        prefix = ""
        m0 = re.match(r"^(\u3000+)", line)
        if m0:
            prefix = m0.group(1)
            body = line[len(prefix):]
        else:
            body = line
        split_at = None
        m = _EMBED_EN_RE.search(body)
        if m:
            split_at = m.start(2)
        else:
            mc = _EMBED_CN_RE.search(body)
            if mc:
                if mc.start(1) == 0 and mc.group(1) == "":
                    # 行首“序号+标题+内容”（四、翻译 ...）→ 在标题后拆
                    split_at = mc.end(2)
                else:
                    split_at = mc.start(2)
        if split_at is None or split_at <= 0:
            out.append(line)
            continue
        before = (prefix + body[:split_at]).rstrip()
        rest = body[split_at:].strip()
        if before:
            out.append(before)
        if rest:
            out.append(rest)
    return out


def _clean_doc_line(s: str) -> str:
    """清理行首/行尾普通空白，但保留 docx 段首缩进标记（\u3000\u3000）。
    整行只有下划线/空白的（翻译答题空格等）视为噪声丢弃。"""
    raw = s or ""
    m = re.match(r"^(\u3000+)(.*)$", raw, re.S)
    if m:
        body = m.group(2).strip()
        if re.fullmatch(r"[_\u3000\s]+", body or ""):
            return ""
        return m.group(1) + body if body else ""
    body = raw.strip()
    if re.fullmatch(r"[_\u3000\s]+", body):
        return ""
    return body


def split_document(text: str) -> list[dict]:
    """文档（作业/试卷）拆题：按小节切分，大题干/小题分离。

    - 阅读/完形小节（阅读理解 / Passage N / 完形填空 …）：题号/选项前的文章识别为
      context（大题干/材料），每道小题独立成题并挂上 context；
    - 完形填空：文后统一选项按空格顺序映射成"第 N 空"；
    - 翻译小节：每条编号/整句 = 一道无选项题；
    - 选择题等：普通拆题。
    返回结构与 split_questions 一致（no/question/options/marked_answers/context）。
    """
    lines = [_clean_doc_line(ln) for ln in (text or "").splitlines() if _clean_doc_line(ln)]
    lines = _split_embedded_sections(lines)
    sections: list[tuple[str, list[str]]] = []  # (kind, lines)
    cur_kind, cur_lines = None, []

    def flush():
        nonlocal cur_lines
        if cur_lines:
            sections.append((cur_kind or "", cur_lines))
        cur_lines = []

    for ln in lines:
        m = _DOC_SECTION_RE.match(ln)
        if m:
            flush()
            cur_kind = m.group(1)
            continue
        if cur_kind is None:
            cur_kind = ""
        cur_lines.append(ln)
    flush()

    out: list[dict] = []
    for kind, sec_lines in sections:
        if "七选五" in kind:
            parsed = _parse_qixuanwu(sec_lines)
        elif any(k in kind for k in _CLOZE_KINDS):
            parsed = _parse_cloze(sec_lines)
        elif any(k in kind for k in _TRANSLATE_KINDS):
            parsed = _parse_translation(sec_lines)
        elif any(k in kind for k in _PASSAGE_KINDS):
            parsed = _parse_passage(sec_lines)
        else:
            parsed = _split([{"text": ln} for ln in sec_lines])
        for q in parsed:
            q["section"] = kind
        out.extend(parsed)
    return out


def _first_q_index(lines: list[str]) -> int:
    for i, ln in enumerate(lines):
        if QSTART_RE.match(ln):
            return i
    return len(lines)




def _merge_para_lines(lines: list[str]) -> list[str]:
    """把大题干里的“续行”并入上一段：无缩进行紧跟缩进段 = 同一视觉段落。

    Word 里作者回车产生的独立 <w:p> 可能不带首行缩进，视觉上仍是上一段的
    延续（如 "If we take a close look ... easier for them.\nFirst of all, ..."）。
    只在 passage/完形/七选五 的上下文里合并，避免把整行标题/题目吞掉。
    """
    out: list[str] = []
    for ln in lines:
        s = ln or ""
        if out and not s.startswith("\u3000") and out[-1].startswith("\u3000\u3000"):
            out[-1] += " " + s.strip()
        else:
            out.append(s)
    return out


def _parse_passage(lines: list[str]) -> list[dict]:
    """阅读理解：题号前的文章 = context，之后每题独立成题并挂 context。"""
    qi = _first_q_index(lines)
    # 文档段落保持（docx 每段一行 + 首行缩进）；不按句子拆分
    ctx = "\n".join(_merge_para_lines(
        [_clean_doc_line(ln) for ln in lines[:qi] if not re.match(r"^" + OPT_SEP, ln)]))
    qs = _split([{"text": ln} for ln in lines[qi:]])
    for q in qs:
        if ctx and len(ctx) >= 20:
            q["context"] = ctx
    return qs


def _parse_cloze(lines: list[str]) -> list[dict]:
    """完形填空：文章内嵌编号空格 + 文后统一 A-D 选项行。

    - 第一个选项行之前 = 文章（context）
    - 文后每个选项行 = 一个空格的选项，按顺序对应空格编号
    """
    opt_idx = None
    for i, ln in enumerate(lines):
        if _OPT_LINE_RE.match(ln):
            opt_idx = i
            break
    if opt_idx is None or opt_idx == 0:
        # 没有独立选项块 → 当作普通阅读
        return _parse_passage(lines)
    ctx = "\n".join(_merge_para_lines([_clean_doc_line(ln) for ln in lines[:opt_idx]]))
    opt_lines = lines[opt_idx:]
    # 从文章里取内嵌空格编号（1..N 的连续序列）
    nums = []
    for n in re.findall(r"(?<![A-Za-z0-9])(\d{1,2})(?![A-Za-z0-9])", ctx):
        n = int(n)
        if not nums and n == 1:
            nums.append(n)
        elif nums and n == nums[-1] + 1:
            nums.append(n)
    out: list[dict] = []
    for i, ln in enumerate(opt_lines):
        parts = re.split(_OPT_LINE_RE.pattern[1:], ln)
        options = {}
        j = 1
        while j + 1 < len(parts):
            letter = parts[j].upper()
            opt = _clean_tail(parts[j + 1])
            if letter in "ABCD" and opt:
                options[letter] = opt
            j += 2
        if not options:
            continue
        no = nums[i] if i < len(nums) else (nums[-1] + (i - len(nums)) + 1 if nums else i + 1)
        item = {"no": no, "question": f"第 {no} 空", "options": options,
                "marked_answers": []}
        if ctx and len(ctx) >= 20:
            item["context"] = ctx
        out.append(item)
    return out




def _parse_qixuanwu(lines: list[str]) -> list[dict]:
    """七选五：短文内嵌 1..N 个空 + 文后 A-G 选项池。
    每个空 = 一道题（选项 = 整个选项池），context = 短文。
    """
    opt_idx = None
    for i, ln in enumerate(lines):
        if _OPT_LINE_RE.match(ln):
            opt_idx = i
            break
    if opt_idx is None or opt_idx == 0:
        # 没有独立选项池 → 当作普通阅读
        return _parse_passage(lines)
    ctx_lines = lines[:opt_idx]
    ctx = "\n".join(_merge_para_lines([_clean_doc_line(ln) for ln in ctx_lines if ln.strip()]))
    # 选项池 A-G
    pool: dict[str, str] = {}
    for ln in lines[opt_idx:]:
        parts = re.split(_OPT_ANY_SPLIT, ln)
        j = 1
        while j + 1 < len(parts):
            letter = parts[j].upper()
            val = _clean_tail(parts[j + 1])
            if re.match(r"^[A-Z]$", letter) and val:
                pool[letter] = val
            j += 2
    if not pool:
        return _parse_passage(lines)
    # 每个空（含 “N. ___” 或孤立 “___”）= 一道题
    blank_re = re.compile(r"(\d{1,2})\s*[.、．]\s*_{3,}|_{3,}")
    out: list[dict] = []
    for ln in ctx_lines:
        for m in blank_re.finditer(ln):
            no_txt = m.group(1) or ""
            out.append({
                "no": int(no_txt) if no_txt else None,
                "question": "第 %s 空" % no_txt if no_txt else "七选五填空",
                "options": dict(pool),
                "marked_answers": [],
            })
    if not out:
        return _parse_passage(lines)
    for q in out:
        if ctx and len(ctx) >= 20:
            q["context"] = ctx
    return out


def _parse_translation(lines: list[str]) -> list[dict]:
    """翻译小节：编号行 / 整句行都算一道无选项题（自评）。"""
    out: list[dict] = []
    cur = None
    for ln in lines:
        qm = QSTART_RE.match(ln)
        if qm:
            if cur and (cur["stem"] or cur["opts"]):
                out.append(cur)
            no = int(qm.group(2))
            cur = {"no": no, "marked": [], "stem": [ln[qm.end():].strip()], "opts": {}}
            continue
        # 无题号的长句/填空句 → 独立一道
        if cur and (cur["stem"] or cur["opts"]):
            out.append(cur)
            cur = None
        cur = {"no": None, "marked": [], "stem": [ln], "opts": {}}
    if cur and (cur["stem"] or cur["opts"]):
        out.append(cur)
    res = []
    for q in out:
        stem = _strip_noise(" ".join(q["stem"]))
        if not stem:
            continue
        item = {"no": q["no"], "question": stem, "options": {},
                "marked_answers": q["marked"]}
        res.append(item)
    return res




# ---------- 题型自动归类（超星式标准题型） ----------
QTYPE_OPTIONS = [
    "单选题", "多选题", "判断题", "填空题",
    "翻译题", "写作题", "阅读理解", "完形填空",
    "七选五", "简答题", "其他",
]

_TRANSLATE_RE = re.compile(
    r"(translate|put\s+the\s+following|translate\s+the\s+following|翻译|汉译英|英译汉|将下列|把下列|译成)", re.I)
_WRITE_RE = re.compile(
    r"(write\s+a|composition|essay|writing|作文|写作|书面表达|按照要求写)", re.I)
_JUDGE_RE = re.compile(
    r"(true\s+or\s+false|t/f|判断|正误|对错|“T”|“F”)", re.I)
_BLANK_RE = re.compile(r"_{3,}|__+|____|\(s\)|\(\s\)|\[\s*\]")

def classify_qtype(question: str = "", options: dict | None = None,
                   context: str = "", section: str = "") -> str:
    """根据题干/选项/大题干/小节名判断标准题型（纯本地启发式，无需 AI）。
    返回超星/专升本标准题型：单选/多选/判断/填空/翻译/写作/阅读理解/完形填空/七选五/简答。
    """
    q = (question or "").strip()
    ql = q.lower()
    opts = options or {}
    n_opt = len(opts)
    ctx = (context or "").strip()
    has_ctx = len(ctx) >= 20
    # 小节名优先（文档结构最可靠）：翻译/七选五/完形/阅读/选择/选词
    sec = (section or "")
    if "七选五" in sec:
        return "七选五"
    if any(k in sec for k in ("翻译", "Translation")):
        return "翻译题"
    if any(k in sec for k in ("选词", "Banked")):
        return "选词填空"
    if any(k in sec for k in ("完形", "Cloze")):
        return "完形填空"
    if any(k in sec for k in ("阅读", "Reading", "Passage", "Text")):
        return "阅读理解"
    if any(k in sec for k in ("选择", "Single", "Choice", "Vocabulary", "词汇")):
        return "单选题"

    # 七选五：选项 >= 7（优先于完形，避免 7 选 1 被误判为完形）
    if n_opt >= 7 or "七选五" in q:
        return "七选五"
    # 完形填空：有大题干+选项，题干是“第 N 空”或多个空格
    if has_ctx and q and ("空" in q or "第" in q) and n_opt >= 2:
        return "完形填空"
    # 多选题：>4 个选项且题干有多选提示
    if n_opt > 4:
        return "多选题"
    if n_opt >= 2:
        # 阅读理解：有大题干（文章）+四选一
        if has_ctx and len(q) <= 200:
            return "阅读理解"
        return "单选题"

    # 无选项
    if _TRANSLATE_RE.search(ql) or _TRANSLATE_RE.search(q):
        return "翻译题"
    if _WRITE_RE.search(ql) or _WRITE_RE.search(q):
        return "写作题"
    if _JUDGE_RE.search(ql) or _JUDGE_RE.search(q):
        return "判断题"
    if _BLANK_RE.search(q) or ("填空" in q) or (has_ctx and "空" in q):
        return "填空题"
    # 无选项且中英混杂（如 "It's up to you____(将来过怎样的生活)" / 中文句子+横线）→ 翻译
    if not opts and re.search(r"[A-Za-z]", q) and re.search(r"[\u4e00-\u9fff]", q):
        return "翻译题"
    # 有大题干（文章）的无选项题→篇章问答/简答
    if has_ctx:
        return "简答题"
    return "其他"


_WATERMARK_CN = ("文亮教育集团", "文亮教育", "教育集团", "文亮", "学科网", "菁优网",
                 "组卷网", "无忧考网", "百度文库", "新浪教育", "学而思", "猿辅导", "作业帮")


def clean_ocr_text(text: str) -> str:
    """清洗 OCR 混入的水印中文字符。

    英文题里被水印（如「文亮教育集团」）盖住时，OCR 常把残字串进题干/选项。
    策略：① 已知教辅水印词直接删；② 英文题里孤立的 1-2 个汉字（残字，如「美」）删；
    ③ 长中文段（翻译题题干/填空提示）保留不动。
    """
    if not text:
        return text
    for w in _WATERMARK_CN:
        text = text.replace(w, "")
    en = re.findall(r"[A-Za-z]", text)
    cn = re.findall(r"[\u4e00-\u9fff]", text)
    if not (en and cn) or len(cn) > len(en):
        return re.sub(r"\s+", " ", text).strip()
    # 英文题：去掉末尾的孤立短中文片段（水印残字，如「育集团」「文亮」），<=6 字
    text = re.sub(r"[\u4e00-\u9fff]{1,6}\s*$", "", text)
    # 英文题：去掉孤立中文残字（1-2 字，前后是英文/空白/标点）
    text = re.sub(r"(?<=[A-Za-z0-9\s.,?;:'\"—-])[\u4e00-\u9fff]{1,2}(?=[A-Za-z0-9\s.,?;:'\"—-]|$)",
                  "", text)
    return re.sub(r"\s+", " ", text).strip()


def merge_contexts(segs: list) -> str:
    """多张图的文章片段按顺序智能拼接：相邻片段找重叠行（归一化比较），去掉重叠。

    场景：一篇文章分两页拍，第 2 张开头与第 1 张结尾有重叠句子 → 去重叠拼成完整一篇。
    """
    segs = [(s or "").strip() for s in segs if (s or "").strip()]
    if not segs:
        return ""
    result = segs[0]
    for seg in segs[1:]:
        a_lines = [l.strip() for l in result.splitlines() if l.strip()]
        b_lines = [l.strip() for l in seg.splitlines() if l.strip()]
        overlap = 0
        for k in range(min(len(a_lines), len(b_lines)), 0, -1):
            ta = "".join(_norm_line_cmp(x) for x in a_lines[-k:])
            tb = "".join(_norm_line_cmp(x) for x in b_lines[:k])
            if ta == tb:
                overlap = k
                break
        result = "\n".join(a_lines + b_lines[overlap:])
    return result


def _norm_line_cmp(s: str) -> str:
    """行归一化：去掉非字母数字（含中文），用于重叠比对。"""
    return re.sub(r"[^a-z0-9\u4e00-\u9fff]", "", s.lower())


def clean_option(text: str) -> str:
    """选项值清理：截断误并进来的下一篇标题/下一题/残字。

    拍题时最后一道题的 D 选项常把图片底部的下一篇文章标题(Passage 3)、
    完形填空残字(____)等并进来，从这些标记处截断即可。
    """
    if not text:
        return text
    # 1. 下一篇标题截断
    text = re.sub(r"(\s|^)Passage\s*\d*.*$", "", text, flags=re.I)
    # 2. 下划线填空残字截断（正常选项不会有 ____）
    text = re.sub(r"\s*_{2,}.*$", "", text)
    return text.strip()


def _edits1(word: str) -> set:
    """一个英文词的所有编辑距离=1 变体（删/插/改一个字符），用于 OCR 拼写纠错。"""
    letters = "abcdefghijklmnopqrstuvwxyz"
    splits = [(word[:i], word[i:]) for i in range(len(word) + 1)]
    return set([L + R[1:] for L, R in splits if R]
               + [L + c + R for L, R in splits for c in letters]
               + [L + c + R[1:] for L, R in splits if R for c in letters])


def correct_spelling(text: str, word_set: set) -> str:
    """OCR 拼写纠错：把不在词库、且编辑距离=1 能唯一命中词库的全小写词自动更正。

    只纠正全小写词 —— 首字母大写/含大写的（专有名词 Rae/Armantrout/Versed/Pulitzer、
    句首 About 等）一律不动。同时做三处保护，避免把正确词改错：
    1) 词形保护：原词去 s/es/ed/ing 后在词库（concerns/deserves 等），不纠；
    2) 只纠长度 >= 原词（插入/替换，OCR 丢字符最常见），不纠删除（防误还原复数/三单）；
    3) 候选唯一才纠（歧义词如 lear 不纠，交给用户手改）。
    """
    if not text or not word_set:
        return text

    def fix(w):
        if not w.islower() or len(w) <= 3 or w in word_set:
            return w
        # 末尾多余字符：lifel -> life（删末尾单字符，排除 s/d 词形后缀）
        if w[:-1] in word_set and w[-1] not in ("s", "d"):
            return w[:-1]
        # 词形变化保护：concerns/deserves/taught/going 等不改
        for suf in ("ing", "ed", "es", "s"):
            if w.endswith(suf) and w[:-len(suf)] in word_set:
                return w
        cands = _edits1(w) & word_set
        if not cands:
            return w
        pool = [c for c in cands if len(c) >= len(w)]
        if len(pool) != 1:
            return w
        return pool[0]

    return re.sub(r"[A-Za-z]+", lambda m: fix(m.group(0)), text)


def ensure_options(q: dict) -> dict:
    """拍照选择题：有 A-D 选项的题补全 ABCD（缺的填占位），保证前端四选项绝对齐全。

    判断题（T/F、对/错）等非 ABCD 选项不受影响。
    """
    opts = q.get("options") or {}
    if not opts:
        return q
    keys = {k.upper() for k in opts.keys()}
    if not keys.issubset({"A", "B", "C", "D", "E", "F", "G"}):
        return q
    if len(keys) <= 1:
        return q
    for letter in "ABCD":
        if letter not in opts:
            opts[letter] = "[未识别，请补全]"
    q["options"] = {k: opts[k] for k in "ABCD" if k in opts}
    return q


def match_bank(question: str) -> dict | None:
    """在语法题库 + 真题库里模糊匹配，命中则返回答案/解析/分类。"""
    qn = _normalize(question)
    if len(qn) < 8:
        return None
    best = None
    for it in _bank():
        bn = _normalize(it["q"])
        if not bn:
            continue
        if qn in bn or (len(bn) >= 8 and bn in qn):
            score = min(len(qn), len(bn)) / max(len(qn), len(bn))
            if best is None or score > best["score"]:
                best = {"score": score, "item": it}
    if best and best["score"] >= 0.55:
        it = best["item"]
        return {"answer": it["ans"], "explanation": it["expl"],
                "category": it["cat"], "source": it["src"],
                "options": it["opts"], "match_score": round(best["score"], 2)}
    return None

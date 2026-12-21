# -*- coding: utf-8 -*-
"""错题库 API：拍照上传 / 自动入库 / 错题重练。"""
import uuid
import re

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile
from pydantic import BaseModel

from ..core.ocr import OCRService
from ..core.wrongbank import WrongBankService

router = APIRouter(prefix="/api/wrongs", tags=["wrongs"])


def _svc(request: Request) -> WrongBankService:
    svc = getattr(request.app.state, "wrong_bank", None)
    if svc is None:
        svc = WrongBankService(request.app.state.db,
                               upload_dir=request.app.state.upload_dir)
        request.app.state.wrong_bank = svc
    return svc


class WrongAdd(BaseModel):
    question: str
    correct_answer: str = ""
    explanation: str = ""
    category: str = ""
    options: dict | None = None
    image_path: str = ""
    context: str = ""


class WrongAnswer(BaseModel):
    choice: str


class ParseBody(BaseModel):
    text: str = ""
    lines: list[dict] | None = None  # OCR 行（带坐标），用于整页智能截图
    image_path: str = ""  # 原图路径，用于对水印遮挡的题裁剪重 OCR 补选项


class BatchItem(BaseModel):
    question: str
    correct_answer: str = ""
    explanation: str = ""
    category: str = ""
    options: dict | None = None
    context: str = ""


class BatchBody(BaseModel):
    items: list[BatchItem]
    image_path: str = ""


class HandBoostBody(BaseModel):
    image_path: str


class ReasonBody(BaseModel):
    reason: str = ""


@router.get("")
def list_wrongs(request: Request, mastered: int | None = None,
                source_type: str | None = None, category: str | None = None,
                reason: str | None = None, source_desc: str | None = None,
                limit: int = 100, offset: int = 0):
    svc = _svc(request)
    return {
        "total": svc.count(mastered, category, source_desc),
        "items": svc.list(mastered=mastered, source_type=source_type,
                          category=category, reason=reason,
                          source_desc=source_desc,
                          limit=min(limit, 200), offset=offset),
    }


@router.get("/stats")
def wrongs_stats(request: Request):
    """薄弱网·考点聚合榜: 错题按考点统计(待练数降序)。"""
    return {"by_category": _svc(request).category_stats()}


@router.get("/{wrong_id}")
def get_wrong(wrong_id: int, request: Request):
    item = _svc(request).get(wrong_id)
    if item is None:
        raise HTTPException(404, f"错题不存在: {wrong_id}")
    return item


@router.post("")
def add_manual(body: WrongAdd, request: Request):
    if not body.question.strip():
        raise HTTPException(400, "题干不能为空")
    return _svc(request).add_manual(body.question.strip(), body.correct_answer,
                                    body.explanation, body.category, body.options,
                                    body.image_path, body.context)


@router.post("/batch")
def add_photo_batch(body: BatchBody, request: Request):
    """拍照多题批量入库：一整页拆出的 N 道题一次写入错题本（同一张图片）。"""
    items = [it.dict() for it in body.items if (it.question or "").strip()]
    if not items:
        raise HTTPException(400, "没有可入库的题目")
    saved = _svc(request).add_batch(items, body.image_path)
    return {"count": len(saved), "items": saved}


def _spell_words(request: Request) -> set:
    """专升本词库英文词集合（懒加载 + 缓存），用于 OCR 拼写纠错。"""
    ws = getattr(request.app.state, "spell_words", None)
    if ws is None:
        try:
            db = request.app.state.db
            ws = {r[0] for r in db._conn.execute("SELECT DISTINCT word FROM words")}
        except Exception:
            ws = set()
        request.app.state.spell_words = ws
    return ws


def _fix_ctx(request: Request, ctx: str) -> str:
    """AI 补全 context 里的下划线残字（拍糊照片 OCR 误识别成填空）。"""
    if "____" not in ctx:
        return ctx
    ai_svc = getattr(request.app.state, "ai_tutor", None)
    if ai_svc is None:
        from ..core.ai_tutor import AITutorService
        ai_svc = AITutorService()
        request.app.state.ai_tutor = ai_svc
    return ai_svc.fix_incomplete(ctx)


def _postprocess(questions: list, request: Request) -> list:
    """题目后处理：词典纠错 + 清洗水印中文 + 选项截断 + ABCD 补齐。"""
    from ..core import question_parser
    word_set = _spell_words(request)
    for q in questions:
        q["question"] = question_parser.clean_ocr_text(
            question_parser.correct_spelling(q.get("question") or "", word_set))
        opts = q.get("options") or {}
        q["options"] = {k: question_parser.clean_option(
            question_parser.clean_ocr_text(
                question_parser.correct_spelling(v or "", word_set))) for k, v in opts.items()}
        question_parser.ensure_options(q)
    return questions


def _parse_page(body: "ParseBody", request: Request):
    """单图解析：优先视觉大模型（整图理解），失败回退 OCR+规则管道。返回 (questions, context)。"""
    from ..core import question_parser
    # 视觉大模型优先（两阶段）：GLM-4V 取文（质量高）→ DeepSeek 结构化
    vision = getattr(request.app.state, "vision_ocr", None)
    if vision is not None and vision.available() and body.image_path:
        try:
            full = request.app.state.upload_dir / body.image_path.replace("uploads/", "")
            ex = vision.extract_text(str(full))
            txt = (ex.get("text") or "").strip()
            if txt:
                ai_svc = getattr(request.app.state, "ai_tutor", None)
                if ai_svc is None:
                    from ..core.ai_tutor import AITutorService
                    ai_svc = AITutorService()
                    request.app.state.ai_tutor = ai_svc
                st = ai_svc.structure_text(txt)
                if st.get("questions"):
                    ctx = (st.get("context") or "").strip()
                    if "____" in ctx:
                        ctx = _fix_ctx(request, ctx)
                    qs = st["questions"]
                    for q in qs:
                        q["context"] = ctx
                    qs = _postprocess(qs, request)
                    if qs:
                        return qs, ctx
        except Exception:
            pass
    # 回退：现有 OCR + 拆题
    if body.lines:
        questions = question_parser.split_questions_geo(body.lines)
    else:
        questions = question_parser.split_questions(body.text)
    # 水印遮挡导致选项不全的题，裁剪原图重 OCR 补选项
    if body.image_path:
        ocr_svc = getattr(request.app.state, "ocr", None)
        if ocr_svc is not None:
            try:
                full = request.app.state.upload_dir / body.image_path.replace("uploads/", "")
                questions = ocr_svc.fill_missing_options(str(full), questions)
            except Exception:
                pass
    questions = _postprocess(questions, request)
    ctx = (questions[0].get("context") or "") if questions else ""
    # AI 补全 context 下划线残字（拍糊照片）
    if "____" in ctx:
        ctx = _fix_ctx(request, ctx)
        for q in questions:
            q["context"] = ctx
    return questions, ctx


@router.post("/parse")
def parse_wrong(body: ParseBody, request: Request):
    """作业帮式拍题解析：OCR/粘贴文本 -> 多道题干+选项 + 作答标记识别 + 题库匹配。"""
    from ..core import question_parser
    questions, _ctx = _parse_page(body, request)
    marked_all: list[str] = []
    out = []
    for q in questions:
        marked_all.extend(q.get("marked_answers") or [])
        item = {"no": q.get("no"), "question": q["question"], "options": q["options"],
                "marked_answers": q.get("marked_answers") or [],
                "context": q.get("context") or "",
                "match": question_parser.match_bank(q["question"])}
        if q.get("bbox") is not None:
            item["bbox"] = q["bbox"]
        out.append(item)
    first = out[0] if out else {"question": "", "options": {}, "marked_answers": [], "match": None}
    # 检测文章/材料是否被拍全：context 以半句话(小写字母/逗号接词)开头 → 开头被截断
    _ctx = (first.get("context") or "").lstrip()
    context_incomplete = bool(_ctx) and bool(re.match(r"^[a-z]", _ctx))
    return {"questions": out, "count": len(out),
            "question": first["question"], "options": first["options"],
            "marked_answers": first["marked_answers"], "match": first["match"],
            "all_marked": list(dict.fromkeys(marked_all)),
            "context_incomplete": context_incomplete}


class ParseMultiBody(BaseModel):
    pages: list[ParseBody] = []


@router.post("/parse-multi")
def parse_multi(body: ParseMultiBody, request: Request):
    """多图拍同一份卷子：逐图独立解析，再智能合并。

    文章片段按顺序去重叠拼接成完整一篇；题目合并后重新编号。
    """
    from ..core import question_parser
    if not body.pages:
        raise HTTPException(400, "没有可解析的图片")
    all_qs: list[dict] = []
    merged_ctx = ""
    used_vision = False
    # ---- 视觉两阶段（优先）：逐页取文 → 合并文本 → DeepSeek 统一结构化（自动按文章逻辑排序）----
    vision = getattr(request.app.state, "vision_ocr", None)
    if (vision is not None and vision.available()
            and all((p.image_path or "").strip() for p in body.pages)):
        try:
            texts: list[str] = []
            for page in body.pages:
                full = request.app.state.upload_dir / page.image_path.replace("uploads/", "")
                ex = vision.extract_text(str(full))
                t = (ex.get("text") or "").strip()
                if t:
                    texts.append(t)
            if texts:
                ai_svc = getattr(request.app.state, "ai_tutor", None)
                if ai_svc is None:
                    from ..core.ai_tutor import AITutorService
                    ai_svc = AITutorService()
                    request.app.state.ai_tutor = ai_svc
                # 关键：所有页文本一次性给 DeepSeek，由它按文章逻辑重排（不依赖用户选图顺序）
                st = ai_svc.structure_text("\n\n".join(texts))
                if st.get("questions"):
                    all_qs = st["questions"]
                    merged_ctx = (st.get("context") or "").strip()
                    used_vision = True
        except Exception:
            all_qs, merged_ctx, used_vision = [], "", False
    # ---- 回退：逐页 OCR + 规则拆题 + 顺序拼接 ----
    if not used_vision:
        ctxs: list[str] = []
        for page in body.pages:
            questions, ctx = _parse_page(page, request)
            if questions:
                # 过滤纯文章伪题(question 为空)，只保留真题目；context 单独收集
                real = [q for q in questions if q.get("question")]
                all_qs.extend(real)
                if ctx:
                    ctxs.append(ctx)
        merged_ctx = question_parser.merge_contexts(ctxs)
    # AI 补全 context 下划线残字
    if "____" in merged_ctx:
        merged_ctx = _fix_ctx(request, merged_ctx)
    # 题目后处理（纠错/清洗/截断/补齐）+ 重新编号 + 统一挂完整文章
    all_qs = _postprocess(all_qs, request)
    for i, q in enumerate(all_qs):
        q["no"] = i + 1
        q["context"] = merged_ctx
    marked_all: list[str] = []
    out = []
    for q in all_qs:
        marked_all.extend(q.get("marked_answers") or [])
        item = {"no": q.get("no"), "question": q["question"], "options": q["options"],
                "marked_answers": q.get("marked_answers") or [],
                "context": merged_ctx,
                "match": question_parser.match_bank(q["question"])}
        if q.get("bbox") is not None:
            item["bbox"] = q["bbox"]
        out.append(item)
    first = out[0] if out else {"question": "", "options": {}, "marked_answers": [], "match": None}
    _ctx = merged_ctx.lstrip()
    context_incomplete = bool(_ctx) and bool(re.match(r"^[a-z]", _ctx))
    return {"questions": out, "count": len(out),
            "question": first["question"], "options": first["options"],
            "marked_answers": first["marked_answers"], "match": first["match"],
            "all_marked": list(dict.fromkeys(marked_all)),
            "context_incomplete": context_incomplete}


@router.post("/ocr")
async def ocr_photo(request: Request, file: UploadFile = File(...)):
    """拍照上传预览：保存图片 + OCR 识别，**不入库**，返回给前端确认编辑。"""
    ext = "." + (file.filename or "jpg").rsplit(".", 1)[-1].lower()
    if ext not in (".jpg", ".jpeg", ".png", ".webp"):
        ext = ".jpg"
    from ..core.upload_guard import read_upload_limited
    data = await read_upload_limited(file)
    if not data:
        raise HTTPException(400, "图片为空")
    img_path = _svc(request).save_photo(data, ext)
    ocr = None
    underlines: list[dict] = []
    ocr_svc = getattr(request.app.state, "ocr", None)
    if ocr_svc is not None:
        full_path = request.app.state.upload_dir / img_path.replace("uploads/", "")
        ocr = ocr_svc.recognize(str(full_path))
        lines = [dict(l) for l in (ocr.get("lines") or [])]
        if lines:
            # 挑战1：精确识别下划线（填空题横线）—— 清洗噪音 + 变成题干里的 ____
            # 注意：OCR 结果有 LRU 缓存，必须复制后再改，不能污染缓存里的原对象
            try:
                underlines = OCRService.detect_underlines(str(full_path))
            except Exception:
                underlines = []
            lines = OCRService.filter_noise(lines, underlines)
            lines = OCRService.sort_reading_order(lines)
            lines = OCRService.insert_underline_marks(lines, underlines)
            ocr = dict(ocr)
            ocr["lines"] = lines
            ocr["text"] = "\n".join(l["text"] for l in lines)
    return {"image_path": img_path, "ocr": ocr,
            "crops": [], "underlines": underlines}


class ClassifyItem(BaseModel):
    no: int | None = None
    question: str = ""
    options: dict | None = None
    context: str = ""


class ClassifyBody(BaseModel):
    items: list[ClassifyItem]


@router.post("/classify")
def classify_questions(body: ClassifyBody, request: Request):
    """AI 批量判定：每道题的题型分类 + 正确答案（DeepSeek，一次调用）。

    优先级：题库匹配 > AI；前端拿到结果后填充“题型/正确答案”并重新渲染。
    无 API Key 时返回 source=local + 空 items，前端回退到题库匹配。
    """
    items = [{"no": it.no, "question": it.question.strip(), "options": it.options, "context": it.context}
             for it in body.items if it.question.strip()]
    if not items:
        raise HTTPException(400, "没有可分类的题目")
    ai_svc = getattr(request.app.state, "ai_tutor", None)
    if ai_svc is None:
        from ..core.ai_tutor import AITutorService
        ai_svc = AITutorService()
        request.app.state.ai_tutor = ai_svc
    return ai_svc.classify_questions(items)


@router.post("/handboost")
async def handboost(request: Request, body: HandBoostBody):
    """手写增强识别（慢，约 1 分钟/页）：PP-OCRv5 server 整页重识别，
    补出 v6 小模型漏掉的手写作答标记（如 ()2. 里的 B、()6. 里的 D）。
    前端在预览弹窗点“手写增强”后调用，完成后自动补答案/刷新列表。"""
    if not body.image_path.strip():
        raise HTTPException(400, "缺少图片")
    full = request.app.state.upload_dir / body.image_path.replace("uploads/", "")
    if not full.exists():
        raise HTTPException(404, "图片不存在，请重新上传")
    ocr_svc = getattr(request.app.state, "ocr", None)
    if ocr_svc is None:
        raise HTTPException(503, "OCR 未就绪")
    ocr = ocr_svc.recognize_handwritten(str(full))
    lines = [dict(l) for l in (ocr.get("lines") or [])]
    if lines:
        try:
            underlines = OCRService.detect_underlines(str(full))
        except Exception:
            underlines = []
        lines = OCRService.filter_noise(lines, underlines)
        lines = OCRService.sort_reading_order(lines)
        lines = OCRService.insert_underline_marks(lines, underlines)
        ocr = dict(ocr)
        ocr["lines"] = lines
        ocr["text"] = "\n".join(l["text"] for l in lines)
    from ..core import question_parser
    qs = question_parser.split_questions_geo(lines)
    out = []
    for q in qs:
        out.append({"no": q.get("no"), "question": q["question"],
                    "options": q["options"],
                    "marked_answers": q.get("marked_answers") or []})
    return {"questions": out, "count": len(out), "ocr": ocr}


@router.post("/photo")
async def add_photo(request: Request, file: UploadFile = File(...),
                    question: str = Form(""), correct_answer: str = Form(""),
                    explanation: str = Form(""), category: str = Form("")):
    """拍照上传：保存图片 + **自动 OCR 识别题目**（RapidOCR，印刷体 ~99%）+ 入库。

    - question 为空时自动 OCR 填充（返回 ocr 字段供前端预览确认）
    - 用户也可手填 question（此时不 OCR）
    """
    ext = "." + (file.filename or "jpg").rsplit(".", 1)[-1].lower()
    if ext not in (".jpg", ".jpeg", ".png", ".webp"):
        ext = ".jpg"
    from ..core.upload_guard import read_upload_limited
    data = await read_upload_limited(file)
    if not data:
        raise HTTPException(400, "图片为空")
    img_path = _svc(request).save_photo(data, ext)
    ocr = None
    if not question.strip():
        ocr_svc = getattr(request.app.state, "ocr", None)
        if ocr_svc is not None:
            full_path = request.app.state.upload_dir / img_path.replace("uploads/", "")
            ocr = ocr_svc.recognize(str(full_path))
            if ocr.get("text"):
                question = ocr["text"]
    item = _svc(request).add_photo(question.strip() or "(拍照题目，待补录题干)",
                                   img_path, correct_answer, explanation, category)
    item["ocr"] = ocr
    return item


@router.patch("/{wrong_id}")
def wrong_reason(wrong_id: int, body: ReasonBody, request: Request):
    """P1-5 错因归因: 词不认识/语法不会/逻辑没懂/粗心(空=清除)。"""
    if not _svc(request).set_reason(wrong_id, body.reason):
        raise HTTPException(404, f"错题不存在: {wrong_id}")
    return {"ok": True}


@router.post("/{wrong_id}/answer")
def answer_wrong(wrong_id: int, body: WrongAnswer, request: Request):
    try:
        return _svc(request).answer(wrong_id, body.choice.strip())
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.delete("/{wrong_id}")
def delete_wrong(wrong_id: int, request: Request):
    if not _svc(request).delete(wrong_id):
        raise HTTPException(404, f"错题不存在: {wrong_id}")
    return {"ok": True}


class BatchDeleteBody(BaseModel):
    ids: list[int] = []


@router.post("/batch-delete")
def batch_delete_wrongs(body: BatchDeleteBody, request: Request):
    """批量删除错题(列表勾选后一次删)。"""
    n = 0
    for i in body.ids:
        try:
            if _svc(request).delete(i):
                n += 1
        except Exception:
            pass
    return {"ok": True, "deleted": n}

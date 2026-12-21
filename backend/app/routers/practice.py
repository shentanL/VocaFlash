# -*- coding: utf-8 -*-
"""语法练习 + 真题练习 API（ADHD 化：micro/normal 短题组 + 提示/口诀/鼓励/小结）。"""
from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile
from pydantic import BaseModel, Field

from ..core.practice import PracticeService

router = APIRouter(prefix="/api/practice", tags=["practice"])


def _svc(request: Request) -> PracticeService:
    svc = getattr(request.app.state, "practice", None)
    if svc is None:
        svc = PracticeService(db=getattr(request.app.state, "db", None))
        request.app.state.practice = svc
    return svc


class GrammarStart(BaseModel):
    category: str | None = None
    count: int | None = Field(default=None, ge=1, le=50)
    mode: str = Field(default="normal", pattern="^(micro|normal)$")


class AnswerBody(BaseModel):
    question_no: int
    choice: str | None = Field(default=None, min_length=1, max_length=1)
    rating: int | None = Field(default=None, ge=0, le=1)



class CustomItem(BaseModel):
    question: str
    options: dict | None = None
    correct_answer: str = ""
    explanation: str = ""
    category: str = ""
    image_path: str = ""
    source: str = ""
    context: str = ""
    qtype: str = ""
    difficulty: int | None = Field(default=None, ge=1, le=3)


class CustomItemsBody(BaseModel):
    items: list[CustomItem]


class CustomStart(BaseModel):
    count: int | None = Field(default=None, ge=1, le=50)
    source: str | None = None


class CustomCompose(BaseModel):
    """超星式组卷：按题型+难度+套别抽题组成新卷。"""
    qtypes: list[str] | None = None
    difficulty_min: int | None = Field(default=None, ge=1, le=3)
    difficulty_max: int | None = Field(default=None, ge=1, le=3)
    source: str = ""
    count: int | None = Field(default=None, ge=1, le=50)


class ExamStart(BaseModel):
    source: str
    section_type: str | None = None
    section_id: str | None = None
    count: int | None = Field(default=None, ge=1, le=30)


@router.get("/grammar/categories")
def grammar_categories(request: Request):
    return {"categories": _svc(request).grammar_categories()}


@router.get("/grammar/status")
def grammar_status(request: Request):
    """各考点题量/未做/待复习统计（练习页显示剩余弹药）。"""
    return _svc(request).grammar_status()


@router.post("/grammar/session")
def grammar_start(body: GrammarStart, request: Request):
    try:
        return _svc(request).start_grammar(body.category, body.count, body.mode)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/grammar/session/{session_id}/answer")
def grammar_answer(session_id: int, body: AnswerBody, request: Request):
    try:
        return _svc(request).answer_grammar(session_id, body.question_no, body.choice)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/custom/parse-doc")
async def custom_parse_doc(request: Request, file: UploadFile = File(...)):
    """文档内容识别：上传 docx/pdf/txt，提取文本并拆分为题目，返回供前端勾选加入自建题库。"""
    from ..core import doc_reader, question_parser
    from ..core.upload_guard import read_upload_limited
    data = await read_upload_limited(file)
    if not data:
        raise HTTPException(400, "文件为空")
    name = file.filename or "doc"
    text = doc_reader.extract_text(name, data)
    if not text.strip():
        raise HTTPException(400, "文档里没提取到文字（仅支持 .docx / .pdf / .txt）")
    questions = question_parser.split_document(text)
    out = []
    for q in questions:
        out.append({"no": q.get("no"), "question": q["question"], "options": q["options"],
                    "marked_answers": q.get("marked_answers") or [],
                    "context": q.get("context") or "",
                    "qtype": question_parser.classify_qtype(
                        q["question"], q["options"], q.get("context") or "", q.get("section") or ""),
                    "match": question_parser.match_bank(q["question"])})
    return {"source": name, "count": len(out), "questions": out, "text": text[:2000]}


@router.get("/custom")
def custom_list(request: Request, limit: int = 100, offset: int = 0):
    """自建练习题库（一个文档 = 一套，按 source 分组）。"""
    svc = _svc(request)
    db = request.app.state.db
    return {"total": db.count_custom_questions(),
            "sets": db.custom_sets(),
            "items": db.custom_questions(limit=min(limit, 200), offset=offset)}


@router.post("/custom/items")
def custom_add(body: CustomItemsBody, request: Request):
    """拍照识别后把选中的题目批量加入自建练习题库。"""
    items = [it.dict() for it in body.items if (it.question or "").strip()]
    if not items:
        raise HTTPException(400, "没有可添加的题目")
    ids = request.app.state.db.add_custom_questions(items)
    return {"count": len(ids), "ids": ids}


@router.delete("/custom/{qid}")
def custom_delete(qid: int, request: Request):
    if not request.app.state.db.delete_custom_question(qid):
        raise HTTPException(404, f"题目不存在: {qid}")
    return {"ok": True}


class CustomBatchDelete(BaseModel):
    ids: list[int] = []


@router.post("/custom/batch-delete")
def custom_batch_delete(body: CustomBatchDelete, request: Request):
    """批量删除自建题(列表勾选后一次删)。"""
    n = 0
    for i in body.ids:
        try:
            if request.app.state.db.delete_custom_question(i):
                n += 1
        except Exception:
            pass
    return {"ok": True, "deleted": n}


@router.post("/custom/apply-answers")
async def custom_apply_answers(request: Request, file: UploadFile = File(...), source: str = Form("")):
    """答案导入：上传答案解析文档，按顺序把答案/解析填入对应套的题目。"""
    from ..core import answer_parser, doc_reader
    from ..core.upload_guard import read_upload_limited
    data = await read_upload_limited(file)
    if not data:
        raise HTTPException(400, "文件为空")
    src = (source or "").strip()
    if not src:
        raise HTTPException(400, "缺少套名（source）")
    text = doc_reader.extract_text(file.filename or "ans.docx", data)
    answers = answer_parser.parse_answers(text)
    if not answers:
        raise HTTPException(400, "答案文档里没识别出答案")
    db = request.app.state.db
    items = [it for it in db.custom_questions(limit=100000, offset=0) if it.get("source") == src]
    items = list(reversed(items))  # 文档原顺序
    matched = 0
    skipped = 0
    for q, ans in zip(items, answers):
        opts = q.get("options") or {}
        letter = ans.get("answer") or ""
        if opts:
            if letter not in opts:
                skipped += 1
                continue
            correct = letter
        else:
            # 无选项题（翻译/自评）：答案可能是文本，跳过字母映射
            skipped += 1
            continue
        db.update_custom_answer(q["id"], correct, answer_parser.simplify_explanation(ans.get("explanation", ""), correct))
        matched += 1
    return {"source": src, "total_answers": len(answers),
            "questions": len(items), "matched": matched, "skipped": skipped}


@router.post("/custom/compose")
def custom_compose(body: CustomCompose, request: Request):
    """超星式组卷：按题型、难度范围、套别从自建题库抽题，组成一份新卷并直接开始练习。"""
    svc = _svc(request)
    db = request.app.state.db
    dmn = body.difficulty_min if body.difficulty_min is not None else 1
    dmx = body.difficulty_max if body.difficulty_max is not None else 3
    pool = db.custom_compose(qtypes=body.qtypes or None,
                             difficulty_min=dmn, difficulty_max=dmx,
                             source=(body.source or "").strip(),
                             limit=body.count or 20)
    if not pool:
        raise HTTPException(404, "这个组合没找到题：换个题型/难度再试")
    count = body.count or len(pool)
    count = max(1, min(count, len(pool), 50))
    pool = pool[:count]
    try:
        return svc.start_custom_from_items(pool, source=(body.source or "").strip(),
                                           mode="compose")
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.patch("/custom/{qid}")
def custom_update(qid: int, body: CustomItem, request: Request):
    """逐题校对（超星式）：改题型/难度/考点/答案/解析。"""
    db = request.app.state.db
    ok = db.update_custom_meta(
        qid,
        qtype=body.qtype,
        difficulty=body.difficulty,
        category=body.category or None,
        correct_answer=body.correct_answer or None,
        explanation=body.explanation or None,
    )
    if not ok:
        raise HTTPException(404, f"题目不存在: {qid}")
    return {"ok": True, "id": qid}


@router.get("/session/{session_id}/resume")
def practice_resume(session_id: int, request: Request):
    """恢复未完成的练习会话（中透退出续学）。"""
    try:
        return _svc(request).resume(session_id)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/custom/session")
def custom_start(body: CustomStart, request: Request):
    try:
        return _svc(request).start_custom(body.count, body.source)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/custom/session/{session_id}/answer")
def custom_answer(session_id: int, body: AnswerBody, request: Request):
    try:
        return _svc(request).answer_custom(session_id, body.question_no,
                                           body.choice, body.rating)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.get("/exams")
def exam_list(request: Request):
    return {"exams": _svc(request).list_exams()}


@router.post("/exams/session")
def exam_start(body: ExamStart, request: Request):
    try:
        return _svc(request).start_exam(body.source, body.section_type,
                                        body.section_id, body.count)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/exams/session/{session_id}/answer")
def exam_answer(session_id: int, body: AnswerBody, request: Request):
    try:
        return _svc(request).answer_exam(session_id, body.question_no, body.choice, body.rating)
    except ValueError as e:
        raise HTTPException(400, str(e))


class TimingBody(BaseModel):
    session_id: int
    question_no: int
    elapsed_ms: int = Field(default=0, ge=0, le=3600000)


@router.post("/timing")
def practice_timing(body: TimingBody, request: Request):
    """WP9：真题小节逐题计时（additive，只记录不改判分）。"""
    return request.app.state.db.record_practice_timing(
        body.session_id, body.question_no, body.elapsed_ms)


@router.get("/timing/summary")
def practice_timing_summary(request: Request):
    return request.app.state.db.practice_timing_summary()

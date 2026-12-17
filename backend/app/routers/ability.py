# -*- coding: utf-8 -*-
"""V3 能力模型 API：四维训练 / 延迟验证 / 阅读迁移（2026-12-05）。"""
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from ..core import ability as ab
from ..core import reading_tutor as rt

router = APIRouter(prefix="/api", tags=["ability"])


def _db(request: Request):
    return request.app.state.db


@router.get("/ability/summary")
def ability_summary(request: Request):
    db = _db(request)
    return {"dims": ab.DIMS, "abilities": db.ability_summary(),
            "delayed": db.delayed_summary(), "mastery": db.mastery_overview()}


@router.get("/ability/weak")
def ability_weak(dim: str, limit: int = 20, request: Request = None):
    db = _db(request)
    if dim not in ab.DIMS:
        raise HTTPException(400, "未知维度")
    return {"dim": dim, "words": db.ability_weak(dim, max(1, min(limit, 100)))}


class TrainBody(BaseModel):
    deck_key: str = "zhuanshengben"
    dim: str
    limit: int = Field(default=10, ge=1, le=50)
    mode: str = ""


@router.post("/ability/train")
def ability_train(body: TrainBody, request: Request):
    try:
        return ab.build_training(_db(request), body.deck_key, body.dim, body.limit,
                                 mode=body.mode)
    except ValueError as e:
        raise HTTPException(400, str(e))


class AbilityAnswerBody(BaseModel):
    deck_key: str = "zhuanshengben"
    dim: str
    word_id: int | None = None
    response: str = ""
    seed: int = 0
    quality: int = 0
    mode: str = ""
    qid: str = ""


@router.post("/ability/answer")
def ability_answer(body: AbilityAnswerBody, request: Request):
    try:
        return ab.submit_answer(_db(request), body.deck_key, body.dim,
                                body.word_id, body.response, body.seed,
                                quality=body.quality, mode=body.mode, qid=body.qid)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.get("/ability/delayed")
def delayed_pending(limit: int = 20, request: Request = None):
    db = _db(request)
    return {"pending": db.delayed_pending(max(1, min(limit, 100))),
            "summary": db.delayed_summary()}


class DelayedAnswerBody(BaseModel):
    test_id: int
    correct: bool
    quality: int = 0


@router.post("/ability/delayed/answer")
def delayed_answer(body: DelayedAnswerBody, request: Request):
    try:
        return _db(request).delayed_answer(body.test_id, body.correct, body.quality)
    except ValueError as e:
        raise HTTPException(400, str(e))


# ---------------- 阅读迁移 ----------------

@router.get("/reading/passages")
def reading_list(limit: int = 20, offset: int = 0):
    return ab.list_passages(max(1, min(limit, 50)), max(0, offset))


@router.get("/reading/passage/{pid}")
def reading_passage(pid: int):
    try:
        return ab.get_passage(pid)
    except ValueError as e:
        raise HTTPException(404, str(e))


class ReadingAnswerBody(BaseModel):
    pid: int
    question_no: int
    choice: str
    causes: list[str] = []


class ReadingExplainBody(BaseModel):
    pid: int
    question_no: int
    force: bool = False


@router.post("/reading/answer")
def reading_answer(body: ReadingAnswerBody, request: Request):
    db = _db(request)
    try:
        res = ab.submit_reading(db, body.pid, body.question_no, body.choice)
        if not res["correct"] and body.causes:
            rt.submit_with_causes(db, body.pid, body.question_no, body.choice, body.causes)
        return res
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/reading/explain")
def reading_explain(body: ReadingExplainBody, request: Request):
    try:
        return rt.generate_explanation(_db(request), body.pid, body.question_no, body.force)
    except ValueError as e:
        raise HTTPException(400, str(e))
    except RuntimeError as e:
        raise HTTPException(503, str(e))


class ReadingCauseBody(BaseModel):
    pid: int
    question_no: int
    choice: str = ""
    causes: list[str] = []


@router.post("/reading/causes")
def reading_causes_save(body: ReadingCauseBody, request: Request):
    return rt.submit_with_causes(_db(request), body.pid, body.question_no,
                                 body.choice, body.causes)


@router.get("/reading/causes")
def reading_causes(request: Request) -> dict:
    return {"known": rt.CAUSES, "stats": _db(request).reading_cause_summary()}

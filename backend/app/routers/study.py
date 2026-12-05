# -*- coding: utf-8 -*-
"""学习会话 API：开始 / 答题 / 结束。"""
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from ..core.scheduler import SessionType
from ..core.study import StudyService

router = APIRouter(prefix="/api/sessions", tags=["study"])


def _service(request: Request) -> StudyService:
    db = request.app.state.db
    svc = StudyService(db)
    return svc


class StartBody(BaseModel):
    deck_key: str
    session_type: SessionType = SessionType.NORMAL
    campaign_level: int | None = None  # 闯关地图：按关卡难度取词
    endless_wave: int | None = None    # 无尽模式：按波次难度递进取词
    new_words: int | None = Field(default=None, ge=1, le=30)  # P2-2 冲刺模式: 指定新词量


class WeakBody(BaseModel):
    word_ids: list[int]


class AnswerBody(BaseModel):
    word_id: int
    quality: int = Field(ge=0, le=5)
    response_time_ms: int = 0
    spelling: str = ""  # 拼写训练：用户输入的单词
    # V3 B2 客观行为（评分校准）：-1=未上报；前端门禁/拼写模式会上报真实值
    first_try_correct: int = -1   # 首次提交即对=1，首错=0
    attempts: int = 1             # 提交次数（含本次）
    saw_answer: int = 0           # 是否点过「看答案」
    hints_used: int = 0           # 提示使用次数


@router.post("/weak")
def start_weak(body: WeakBody, request: Request):
    """???????????????????????????????????"""
    try:
        return _service(request).start_weak_session(body.word_ids)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.get("/pending")
def pending_session(request: Request, deck_key: str = ""):
    """该词库是否有未完成会话（中透退出可续学）。"""
    if not deck_key:
        raise HTTPException(400, "缺少 deck_key")
    try:
        info = _service(request).pending_session(deck_key)
    except ValueError as e:
        raise HTTPException(400, str(e))
    return info or {"session_id": None, "remaining": 0}


@router.post("/{session_id}/resume")
def resume_session(session_id: int, request: Request):
    """续学：接上次未完成的会话，从剩余卡继续。"""
    try:
        return _service(request).resume_session(session_id)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/{session_id}/abandon")
def abandon_session(session_id: int, request: Request):
    """主动放弃未完成会话：已答题照常计入历史，剩余卡不再提供续学。"""
    try:
        return _service(request).abandon_session(session_id)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/start")
def start_session(body: StartBody, request: Request):
    try:
        return _service(request).start_session(body.deck_key, body.session_type,
                                               body.campaign_level, body.endless_wave,
                                               body.new_words)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/{session_id}/answer")
def answer(session_id: int, body: AnswerBody, request: Request):
    try:
        return _service(request).answer(session_id, body.word_id,
                                        body.quality, body.response_time_ms,
                                        body.spelling,
                                        body.first_try_correct, body.attempts,
                                        body.saw_answer, body.hints_used)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/{session_id}/finish")
def finish(session_id: int, request: Request):
    try:
        return _service(request).finish_session(session_id)
    except ValueError as e:
        raise HTTPException(400, str(e))

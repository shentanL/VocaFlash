# -*- coding: utf-8 -*-
"""每周测评 API（2026-12）：状态/开始/恢复/作答/提交/历史。"""
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from ..core.weekly import WeeklyAssessmentService

router = APIRouter(prefix="/api/weekly", tags=["weekly"])


def _svc(request: Request) -> WeeklyAssessmentService:
    return WeeklyAssessmentService(request.app.state.db)


@router.get("/status")
def weekly_status(request: Request):
    return _svc(request).status()


@router.post("/start")
def weekly_start(request: Request, week_start: str | None = None):
    try:
        return _svc(request).start(week_start)
    except ValueError as e:
        raise HTTPException(409, str(e))


@router.get("/assessment/{assessment_id}")
def weekly_assessment(assessment_id: int, request: Request):
    try:
        return _svc(request).state(assessment_id)
    except ValueError as e:
        raise HTTPException(404, str(e))


class WeeklyAnswerBody(BaseModel):
    question_id: int
    response: str = Field(default="", max_length=500)


@router.post("/assessment/{assessment_id}/continue")
def weekly_continue(assessment_id: int, request: Request):
    try:
        return _svc(request).continue_after_checkpoint(assessment_id)
    except ValueError as e:
        raise HTTPException(404, str(e))


@router.post("/assessment/{assessment_id}/pause")
def weekly_pause(assessment_id: int, request: Request):
    try:
        return _svc(request).pause(assessment_id)
    except ValueError as e:
        raise HTTPException(404, str(e))


@router.post("/assessment/{assessment_id}/answer")
def weekly_answer(assessment_id: int, body: WeeklyAnswerBody, request: Request):
    try:
        return _svc(request).answer(assessment_id, body.question_id, body.response)
    except ValueError as e:
        raise HTTPException(404, str(e))


@router.post("/assessment/{assessment_id}/submit")
def weekly_submit(assessment_id: int, request: Request):
    try:
        return _svc(request).submit(assessment_id)
    except ValueError as e:
        raise HTTPException(409, str(e))


@router.get("/remediation")
def weekly_remediation(request: Request):
    return {"words": _svc(request).remediation()}


@router.get("/history")
def weekly_history(limit: int = 20, request: Request = None):
    return {"history": _svc(request).history(limit)}

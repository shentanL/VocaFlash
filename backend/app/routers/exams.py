# -*- coding: utf-8 -*-
"""考试倒计时 API：配置考试 + 剩余天数。"""
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from ..core.countdown import ExamCountdownService

router = APIRouter(prefix="/api/exam-countdown", tags=["exam-countdown"])


def _svc(request: Request) -> ExamCountdownService:
    svc = getattr(request.app.state, "countdown", None)
    if svc is None:
        svc = ExamCountdownService(request.app.state.db)
        request.app.state.countdown = svc
    return svc


class ExamAdd(BaseModel):
    name: str
    exam_date: str  # YYYY-MM-DD
    exam_type: str = "other"


@router.get("")
def list_exams(request: Request):
    return {"exams": _svc(request).list()}


@router.post("")
def add_exam(body: ExamAdd, request: Request):
    try:
        return _svc(request).add(body.name.strip(), body.exam_date, body.exam_type)
    except ValueError as e:
        raise HTTPException(400, f"日期格式无效: {e}")


@router.delete("/{exam_id}")
def delete_exam(exam_id: int, request: Request):
    if not _svc(request).delete(exam_id):
        raise HTTPException(404, f"考试不存在: {exam_id}")
    return {"ok": True}

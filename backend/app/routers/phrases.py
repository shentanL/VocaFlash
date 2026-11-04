# -*- coding: utf-8 -*-
"""固定搭配学习端点(2026-09): 独立入口, FSRS 间隔重复, 5→8 组/天按周递增。"""
import datetime

from fastapi import APIRouter, Request
from pydantic import BaseModel

from ..core.phrases import today_plan, review

router = APIRouter(prefix="/api", tags=["phrase"])


class ReviewBody(BaseModel):
    phrase: str
    correct: bool


@router.get("/phrase/today")
def phrase_today(request: Request):
    db = request.app.state.db
    today = datetime.date.today().isoformat()
    return today_plan(db, today)


@router.post("/phrase/review")
def phrase_review(body: ReviewBody, request: Request):
    db = request.app.state.db
    today = datetime.date.today().isoformat()
    return review(db, body.phrase, body.correct, today)


@router.post("/phrase/done")
def phrase_done(request: Request):
    db = request.app.state.db
    today = datetime.date.today().isoformat()
    db.mark_phrase_done(today)
    return {"ok": True, "done_days": db.phrase_done_count()}

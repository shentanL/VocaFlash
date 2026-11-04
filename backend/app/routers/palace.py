# -*- coding: utf-8 -*-
"""睡前晨间 + 故事串 + 生成效应 API。"""
import datetime

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from ..core.palace import (daily_plan, stubborn_words, BEDTIME_MAX,
                           MORNING_MAX, bedtime_words_for)
from ..core.study import StudyService

router = APIRouter(prefix="/api", tags=["rhythm"])


def _db(request: Request):
    return request.app.state.db


def _svc(request: Request) -> StudyService:
    return StudyService(_db(request))


def _light_words(words: list[dict]) -> list[dict]:
    """去掉内部排序字段，只留前端渲染需要的词信息。"""
    out = []
    for w in words or []:
        out.append({"word": w.get("word", ""), "phonetic": w.get("phonetic", ""),
                    "meaning": w.get("meaning", ""), "example": w.get("example", ""),
                    "example_cn": w.get("example_cn", "")})
    return out


@router.get("/rhythm/today")
def rhythm_today(request: Request, deck: str = "zhuanshengben"):
    """每日计划：晨新词 → 白天复习 → 睡前顽固词 → 次日晨复盘(顽固词数量可变)。"""
    db = _db(request)
    today = datetime.date.today().isoformat()
    plan = daily_plan(db, today, deck_key=deck)
    bed_words, bed_kind = bedtime_words_for(db, today, deck_key=deck, limit=BEDTIME_MAX)
    plan["bedtime_words"] = _light_words(bed_words)
    plan["bedtime_kind"] = bed_kind
    plan["morning_words"] = _light_words(stubborn_words(db, today, deck_key=deck, limit=MORNING_MAX))
    return plan


class BedtimeDoneBody(BaseModel):
    word_count: int = 0


@router.post("/rhythm/bedtime/done")
def rhythm_bedtime_done(body: BedtimeDoneBody, request: Request):
    db = _db(request)
    today = datetime.date.today().isoformat()
    db.mark_rhythm_done(today, "bedtime", body.word_count)
    return {"ok": True}


@router.post("/rhythm/morning/done")
def rhythm_morning_done(request: Request):
    db = _db(request)
    today = datetime.date.today().isoformat()
    db.mark_rhythm_done(today, "morning", 0)
    return {"ok": True}

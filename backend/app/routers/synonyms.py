# -*- coding: utf-8 -*-
"""一意多词训练端点(2026-09): 一天一次, 21 天一个周期累加, 不依赖所选词库。"""
import datetime

from fastapi import APIRouter, Request

from ..core.synonyms import today_groups

router = APIRouter(prefix="/api", tags=["synonym"])


@router.get("/synonym/today")
def synonym_today(request: Request):
    db = request.app.state.db
    today = datetime.date.today().isoformat()
    done = db.synonym_done_today(today)
    cnt = db.synonym_done_count()
    if done:
        return {"done": True, "groups": [], "cycle": cnt // 21 + 1, "done_count": cnt}
    return {"done": False, "groups": today_groups(cnt),
            "cycle": cnt // 21 + 1, "done_count": cnt}


@router.post("/synonym/done")
def synonym_done(request: Request):
    db = request.app.state.db
    today = datetime.date.today().isoformat()
    db.mark_synonym_done(today)
    return {"ok": True}

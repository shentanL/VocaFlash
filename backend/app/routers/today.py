# -*- coding: utf-8 -*-
"""今日学习中心：把新词、复习、薄弱、延迟、阅读、错题聚合成一张真实清单。

只读聚合，不写任何学习记录；未测/未完成如实显示，不虚构成就。
"""
from __future__ import annotations

import datetime

from fastapi import APIRouter, HTTPException, Request

from ..core import ability as ab
from ..core import plans

router = APIRouter(prefix="/api", tags=["today"])


@router.get("/today/plan")
def today_plan(deck: str = "zhuanshengben", request: Request = None):
    db = request.app.state.db
    did = db._deck_id(deck)
    if did is None:
        raise HTTPException(400, f"未知词库: {deck}")
    today = datetime.date.today().isoformat()

    learned = db._query(
        "SELECT COUNT(*) FROM review_state r JOIN words w ON w.id=r.word_id WHERE w.deck_id=?",
        (did,))[0][0]
    new_target, review_target = plans.daily_quotas(deck, learned)
    new_done = db.new_learned_today(did, today)
    review_done = db._query(
        "SELECT COUNT(*) FROM session_answers a JOIN words w ON w.id=a.word_id"
        " WHERE w.deck_id=? AND substr(a.answered_at,1,10)=? AND a.event_type='formal_review'",
        (did, today))[0][0]
    due = db.due_words(did, today, 500)
    delayed = db.delayed_summary()
    ab_sum = db.ability_summary()

    weak = []
    for dim, label in ab.DIMS.items():
        rows = db.ability_weak(dim, 200)
        if rows:
            weak.append({"dim": dim, "label": label, "words": len(rows)})

    wrong = db._query(
        "SELECT COUNT(*) FROM wrong_questions WHERE mastered IS NULL OR mastered=0")[0][0]
    passages = len(ab._exam_sections())

    return {
        "date": today,
        "deck": deck,
        "new": {"target": new_target, "done": new_done,
                "remaining": max(0, new_target - new_done), "label": "今日新词"},
        "review": {"target": review_target, "done": review_done,
                   "due": len(due), "remaining": len(due), "label": "到期复习"},
        "weak": {"dims": weak, "total": sum(x["words"] for x in weak),
                 "label": "薄弱专项"},
        "delayed": {"pending": len(db.delayed_pending(1000)),
                    "label": "延迟测试"},
        "reading": {"passages": passages, "suggest": 1, "label": "阅读训练"},
        "wrong": {"unmastered": wrong, "label": "错题重练"},
        "optional": ["weak", "reading"],
        "must": ["new", "review", "delayed"],
    }

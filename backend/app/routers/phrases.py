# -*- coding: utf-8 -*-
"""固定搭配学习端点（2026-11 改造）：独立 FSRS + 到期复习 + 错题本 + 统计。

旧客户端兼容：POST /phrase/review 只传 {phrase, correct} 时，
correct=true → Good(3)，correct=false → Again(1)。
"""
import datetime

from fastapi import APIRouter, Request
from pydantic import BaseModel

from ..core import phrases
from ..core.phrases import today_plan, review, mistakes, stats, all_cards, categories

router = APIRouter(prefix="/api", tags=["phrase"])


class ReviewBody(BaseModel):
    phrase: str
    rating: int = None            # 1=again 2=hard 3=good 4=easy
    correct: bool = None          # 旧客户端兼容
    request_id: str = ""
    formal: bool = None           # False = 额外练习（不改 FSRS）


@router.get("/phrase/today")
def phrase_today(request: Request):
    db = request.app.state.db
    today = datetime.date.today().isoformat()
    return today_plan(db, today)


@router.post("/phrase/review")
def phrase_review(body: ReviewBody, request: Request):
    db = request.app.state.db
    today = datetime.date.today().isoformat()
    rating = body.rating
    if rating is None:
        if body.correct is None:
            return {"error": "缺少 rating（1-4）或 correct"}
        rating = 3 if body.correct else 1
    if not isinstance(rating, int) or rating not in (1, 2, 3, 4):
        return {"error": "rating 必须是 1/2/3/4"}
    phrase = (body.phrase or "").strip()
    if not phrase:
        return {"error": "短语不能为空"}
    return review(db, phrase, rating, today, request_id=(body.request_id or "").strip()[:64],
                  formal=body.formal)


@router.post("/phrase/done")
def phrase_done(request: Request):
    """标记今天已完成（幂等：同一天重复点击不增加 done_days）。"""
    db = request.app.state.db
    today = datetime.date.today().isoformat()
    db.mark_phrase_done(today)
    return {"ok": True, "done_days": db.phrase_done_count(), "date": today}


@router.get("/phrase/mistakes")
def phrase_mistakes(request: Request):
    """错题本：again=最近一次评分为忘了（真错题），hard=最近一次吃力（提示性）。"""
    return mistakes(request.app.state.db)


@router.get("/phrase/stats")
def phrase_stats(request: Request):
    return stats(request.app.state.db)


@router.get("/phrase/all")
def phrase_all(request: Request, cat: str = "", limit: int = 0):
    """全部短语回顾（额外练习，不修改未到期 FSRS 状态）。"""
    return all_cards(request.app.state.db, cat=cat, limit=limit)


@router.get("/phrase/categories")
def phrase_categories():
    return {"items": categories()}


@router.get("/phrases/lookup")
def phrase_lookup(phrase: str = ""):
    """查短语意思（翻译页点搭配时用）。

    数据源两路：
      1) phrase_detail.json —— 496 条，带释义 + 分类 + 例句
      2) word_collocations —— 按短语里每个实词反查常考搭配（覆盖「a bit of」这类量词短语）
    两者合计覆盖翻译句库 742 条搭配的 98%。
    """
    from fastapi import HTTPException
    from ..core.phrases import load_detail
    from ..core import word_collocations as wc
    p = (phrase or "").strip()
    if not p:
        raise HTTPException(400, "缺少短语")
    low = p.lower()
    for k, v in load_detail().items():
        if k.lower().strip() == low:
            return {"phrase": k, "meaning": v.get("meaning", ""), "cat": v.get("cat", ""),
                    "examples": (v.get("examples") or [])[:1], "found": True, "source": "detail"}
    STOP = {"a", "an", "the", "of", "to", "in", "on", "for", "up", "out", "with",
            "at", "by", "from", "as", "and", "or", "be", "is", "are", "was", "were",
            "any", "no", "all"}
    ws = [w for w in low.replace("-", " ").split() if w not in STOP] or low.split()
    for w in ws[:4]:
        for g in (wc.get(w) or []):
            if (g.get("p") or "").lower().strip() == low:
                return {"phrase": g.get("p", p), "meaning": g.get("m", ""),
                        "cat": "", "examples": [], "found": True, "source": "collocation"}
    return {"phrase": p, "meaning": "", "cat": "", "examples": [],
            "found": False, "source": ""}

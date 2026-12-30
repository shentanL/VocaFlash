# -*- coding: utf-8 -*-
"""统计 API：总览 / 每日曲线 / 打卡。"""
from fastapi import APIRouter, Request

from ..core.study import StudyService

router = APIRouter(prefix="/api/stats", tags=["stats"])


@router.get("/overview")
def overview(request: Request):
    return StudyService(request.app.state.db).overview()


@router.get("/daily")
def daily(days: int = 7, request: Request = None):
    days = max(1, min(days, 90))
    return {"days": StudyService(request.app.state.db).daily_history(days)}


@router.get("/retention")
def retention(request: Request):
    """F3 校准报告：延迟/回访探针的预测可提取性 vs 实际正确率。"""
    return request.app.state.db.retention_report()


@router.get("/streak")
def streak(request: Request):
    svc = StudyService(request.app.state.db)
    return {"streak_days": svc.calc_streak()}


_DUE_CACHE: dict[tuple[str, str], tuple[float, dict]] = {}
_DUE_TTL = 10.0


def due_overview_data(db) -> dict:
    """计算 /api/stats/due 数据（带 10s 缓存：首页/背单词入口都依赖它）。"""
    import datetime
    import time as _t
    today = datetime.date.today().isoformat()
    key = (str(getattr(db, "db_path", id(db))), today)
    now = _t.monotonic()
    ent = _DUE_CACHE.get(key)
    if ent and now - ent[0] < _DUE_TTL:
        return ent[1]
    decks = []
    from ..vocab import VISIBLE_DECKS
    all_decks = db.list_decks()
    # 临时只展示专升本词库（其余先隐藏；恢复时把 vocab.VISIBLE_DECKS 改为 None）
    if VISIBLE_DECKS:
        all_decks = [d for d in all_decks if d["key"] in VISIBLE_DECKS]
    from ..core.level import deck_quota, learned_count
    _learned = learned_count(db)
    for d in all_decks:
        deck_id = db._deck_id(d["key"])
        new_n = db.new_word_count(deck_id)
        _nd, _rd = deck_quota(d["key"], _learned)
        # P2-1: 真实已学 = review_state 有记录的词数(非 total-new, 后者会把 blocked 词误算成已学)
        lrows = db._query(
            "SELECT COUNT(DISTINCT r.word_id) FROM review_state r"
            " JOIN words w ON w.id = r.word_id WHERE w.deck_id = ?", (deck_id,))
        cross_n = db.cross_deck_learned_count(deck_id)
        covered_n = db.pool_covered_count(deck_id)
        decks.append({"key": d["key"], "name": d["name"], "level": d["level"],
                      "due": db.due_count(deck_id, today),
                      "upcoming": db.upcoming_due_count(deck_id, today),
                      "new": new_n,
                      "learned": lrows[0][0],
                      "total": db.word_count(d["key"]),
                      "pool": db.pool_count(deck_id),
                      "learned_pool": covered_n,
                      "learned_pool_local": db.pool_learned_count(deck_id),
                      "cross_deck_learned": cross_n,
                      "new_daily": _nd, "review_daily": _rd})
    merged_info = None
    try:
        merged_info = StudyService(db).merged_round_two_info()
        if merged_info and merged_info.get("active"):
            prev = StudyService(db).preview_standard_session("zhuanshengben")
            if prev:
                merged_info = dict(merged_info)
                merged_info["preview"] = prev
    except Exception:
        merged_info = None
    data = {"today": today, "decks": decks,
            "total_due": sum(x["due"] for x in decks),
            "total_new": sum(x["new"] for x in decks),
            "merged_round2": merged_info}
    _DUE_CACHE[key] = (now, data)
    return data


@router.get("/due")
def due_overview(request: Request):
    """今日到期复习 + 可学新词（按词库分组）—— 首页'今天该学什么'的真实数据源。"""
    return due_overview_data(request.app.state.db)


@router.get("/level")
def level(request: Request):
    """学习等级与每日配额(2026-09 等级递进)。"""
    from ..core.level import level_info, learned_count
    db = request.app.state.db
    li = level_info(learned_count(db))
    return {
        "level": li.level,
        "title": li.title,
        "learned": li.learned,
        "new_daily": li.new_daily,
        "review_daily": li.review_daily,
        "next_threshold": li.next_threshold,
        "progress": round(li.progress, 3),
    }


_SQ_CACHE: dict[int, tuple[float, dict]] = {}


@router.get("/selection_quality")
def selection_quality(days: int = 90, request: Request = None):
    """抽词质量指标（V2.1）：真实答题记录计算，含样本量与不足标记。

    10k 行窗口查询在并发下约 3.5s，加 30 秒 TTL 缓存（数据变化在 30s 内可见）。
    """
    import time as _t
    from ..core.selection_metrics import selection_quality as _sq
    now = _t.time()
    hit = _SQ_CACHE.get(days)
    if hit and now - hit[0] < 30:
        return {**hit[1], "cached": True}
    data = _sq(request.app.state.db, days=days)
    _SQ_CACHE[days] = (now, data)
    return {**data, "cached": False}


@router.get("/history")
def history(request: Request):
    """全历史每日汇总（学习记录卡）：从第一天到今天每天总卡数 + 累计。"""
    db = request.app.state.db
    days = db.all_daily_history()
    return {
        "days": days,
        "total_days": len(days),
        "total_cards": sum(d["new_count"] + d["review_count"] for d in days),
        "total_new": sum(d["new_count"] for d in days),
        "total_review": sum(d["review_count"] for d in days),
        "total_seconds": sum(d["study_seconds"] for d in days),
    }


@router.get("/today_words")
def today_words(request: Request, date: str = None):
    """某天（默认今天）背过的单词明细。"""
    import datetime
    db = request.app.state.db
    d = date or datetime.date.today().isoformat()
    return {"date": d, "words": db.today_words(d)}


@router.get("/history_words")
def history_words(request: Request):
    """全历史逐日单词明细（路径线总览页）。"""
    return {"days": request.app.state.db.days_with_words()}

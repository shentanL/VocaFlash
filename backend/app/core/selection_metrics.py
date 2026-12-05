# -*- coding: utf-8 -*-
"""抽词质量指标（V2.1，2026-12-05）。

全部指标来自真实答题记录（session_answers / session_retry / review_state），
并显式返回样本量；样本不足时 `insufficient=True`，不得把「当前正确率」
冒充「长期保持率」。
"""
from __future__ import annotations

import datetime


def _scalar(db, sql: str, params=()):
    rows = db._query(sql, params)
    return rows[0][0] if rows and rows[0] else 0


def selection_quality(db, days: int = 90) -> dict:
    days = max(7, min(int(days or 90), 365))
    today = datetime.date.today()
    since = (today - datetime.timedelta(days=days)).isoformat()

    # 1) 首次答题正确率（只统计上报了 first_try 的门禁/拼写卡）
    ft_total = _scalar(db,
        "SELECT COUNT(*) FROM session_answers WHERE first_try_correct IN (0,1)"
        " AND answered_at >= ?", (since,)) or 0
    ft_ok = _scalar(db,
        "SELECT COUNT(*) FROM session_answers WHERE first_try_correct=1"
        " AND answered_at >= ?", (since,)) or 0

    # 2) 重复率：某张卡出现时，该词在过去 N 天内是否出现过（跨会话）
    def _repeat_rate(n: int) -> dict:
        num = _scalar(db, """
            SELECT COUNT(*) FROM session_answers a
            WHERE a.answered_at >= ? AND EXISTS(
              SELECT 1 FROM session_answers b
              WHERE b.word_id = a.word_id AND b.session_id <> a.session_id
                AND date(b.answered_at) BETWEEN date(a.answered_at, ?) AND date(a.answered_at, '-1 day'))
        """, (since, f"-{n} day")) or 0
        # 非计划重复：上一次出现不是正式复习（强化练习/拼写/新词），才算「机械重复」
        unplanned = _scalar(db, """
            SELECT COUNT(*) FROM session_answers a
            WHERE a.answered_at >= ? AND EXISTS(
              SELECT 1 FROM session_answers b
              WHERE b.word_id = a.word_id AND b.session_id <> a.session_id
                AND date(b.answered_at) BETWEEN date(a.answered_at, ?) AND date(a.answered_at, '-1 day')
                AND COALESCE(b.event_type,'') <> 'formal_review')
        """, (since, f"-{n} day")) or 0
        den = _scalar(db, "SELECT COUNT(*) FROM session_answers WHERE answered_at >= ?",
                      (since,)) or 0
        return {"window_days": n, "repeated": num, "unplanned": unplanned, "total": den,
                "rate": round(num / den, 4) if den else None,
                "unplanned_rate": round(unplanned / den, 4) if den else None}

    # 3) 延迟保持率：formal_review 中，距上一次同词正式复习 ≥7 / ≥21 天的正确率
    def _retention(min_gap: int, strict: bool = True) -> dict:
        """strict=True 只算 formal_review（旧数据缺 event_type 会样本不足）；
        strict=False 用任意历史答题估算（样本多，但含强化练习/拼写，口径更宽）。"""
        cond = "event_type='formal_review'" if strict else "1=1"
        # 用窗口函数取「上一次答题时间」，避免逐行相关子查询（10k 行会超时）
        rows = db._query(f"""
            SELECT quality, julianday(answered_at) - julianday(prev_ts) AS gap FROM (
              SELECT quality, answered_at,
                     LAG(answered_at) OVER (PARTITION BY word_id ORDER BY answered_at) AS prev_ts
              FROM session_answers WHERE {cond}
            ) WHERE prev_ts IS NOT NULL AND answered_at >= ?
        """, (since,))
        gaps = [(q, g) for q, g in rows if g is not None and g >= min_gap]
        n = len(gaps)
        ok = sum(1 for q, _ in gaps if int(q or 0) >= 3)
        return {"min_gap_days": min_gap, "sample": n,
                "correct": ok, "rate": round(ok / n, 4) if n else None,
                "insufficient": n < 30}

    # 4) 覆盖率：已学 / 学习池
    coverage = {}
    try:
        for d in db.list_decks():
            did = db._deck_id(d["key"])
            total = db.pool_count(did)
            learned = db.pool_learned_count(did)
            coverage[d["key"]] = {"learned": learned, "pool": total,
                                  "rate": round(learned / total, 4) if total else None}
    except Exception:
        coverage = {}

    # 5) 重学比例：重学队列卡 / 会话卡
    retry = _scalar(db, "SELECT COUNT(*) FROM session_retry s JOIN study_sessions ss"
                        " ON ss.id=s.session_id WHERE ss.started_at >= ?", (since,)) or 0
    cards = _scalar(db, "SELECT COUNT(*) FROM session_cards c JOIN study_sessions ss"
                        " ON ss.id=c.session_id WHERE ss.started_at >= ?", (since,)) or 0

    # 6) 生词本回流率：collected=1 的词占比（学过词中）
    learned_all = _scalar(db, "SELECT COUNT(*) FROM review_state") or 0
    collected = _scalar(db, "SELECT COUNT(*) FROM review_state WHERE collected=1") or 0

    return {
        "window_days": days,
        "first_try": {"total": ft_total, "correct": ft_ok,
                      "rate": round(ft_ok / ft_total, 4) if ft_total else None,
                      "insufficient": ft_total < 30},
        "repeat": [_repeat_rate(1), _repeat_rate(3), _repeat_rate(7)],
        "retention": [_retention(7), _retention(21)],
        "retention_broad": [_retention(7, strict=False), _retention(21, strict=False)],
        "coverage": coverage,
        "redo_ratio": {"retry_cards": retry, "total_cards": cards,
                       "rate": round(retry / cards, 4) if cards else None},
        "collected": {"collected": collected, "learned": learned_all,
                      "rate": round(collected / learned_all, 4) if learned_all else None},
    }

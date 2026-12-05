# -*- coding: utf-8 -*-
"""数据完整性审计（2026-12-03）。

背景：历史库出现过两类「不严谨」：
  1. 26 天 daily_stats 是机械复制的同一组数字（59/120/179/0 等，100% 全对）——脚本化数据；
  2. 同一会话被重复结算，导致单日统计翻倍（12-01 多算 13 张新词）。
本模块提供可重复执行的只读审计，供 CLI（scripts/audit_data.py）与 pytest 共用。

输出：violations 列表，每条 {code, severity, detail}；severity ∈ {error, warn}。
"""
from __future__ import annotations

import sqlite3
from collections import defaultdict

VALID_MASTERY = {"learning", "consolidating", "long_term", "relearning"}


def audit(conn: sqlite3.Connection) -> list[dict]:
    conn.row_factory = sqlite3.Row
    v: list[dict] = []
    cur = conn.cursor()

    def add(code: str, severity: str, detail: str):
        v.append({"code": code, "severity": severity, "detail": detail})

    # A1 每日统计内部一致性：对+错 必须等于 新+复习
    bad = cur.execute(
        "SELECT date, new_count, review_count, correct, wrong FROM daily_stats"
        " WHERE correct + wrong <> new_count + review_count").fetchall()
    for r in bad:
        add("A1_DAILY_INTERNAL", "error",
            f"{r['date']}: 新{r['new_count']}+复{r['review_count']} 但 对{r['correct']}+错{r['wrong']}")

    # A2 可疑聚合：整行完全相同且重复 ≥3 次、0 错。
    # 仅当这些行都**不是** answers 来源时才报（answers 来源已与逐卡记录逐日核对，
    # 完全相同的两三天属于真实巧合，不算可疑）。
    has_source = cur.execute(
        "SELECT 1 FROM pragma_table_info('daily_stats') WHERE name='source'").fetchone()
    src_expr = "COALESCE(source,'legacy')" if has_source else "'legacy'"
    rows = cur.execute(f"SELECT date, new_count, review_count, correct, wrong,"
                       f" {src_expr} AS src FROM daily_stats").fetchall()
    groups = defaultdict(list)
    for r in rows:
        groups[(r["new_count"], r["review_count"], r["correct"], r["wrong"])].append(r)
    for k, items in groups.items():
        if len(items) >= 3 and k[3] == 0 and all(it["src"] != "answers" for it in items):
            dates = [it["date"] for it in items]
            add("A2_DUPLICATE_ROWS", "warn",
                f"{len(dates)} 天完全相同的统计 (新{k[0]}/复{k[1]}/对{k[2]}/错{k[3]}): {dates[:6]}…")

    # A3 逐卡记录 vs 每日统计 不一致（仅比较有逐卡记录的日期）
    ans = {r[0]: (r[1], r[2], r[3]) for r in cur.execute(
        "SELECT date(answered_at) AS d,"
        " SUM(CASE WHEN is_new=1 THEN 1 ELSE 0 END),"
        " SUM(CASE WHEN is_new=0 THEN 1 ELSE 0 END),"
        " SUM(CASE WHEN quality>=3 THEN 1 ELSE 0 END)"
        " FROM session_answers WHERE answered_at <> '' GROUP BY date(answered_at)")}
    # 只有 source='answers' 的日期可逐日核对（legacy 行无逐卡记录，单独标注）
    ds = {r["date"]: (r["new_count"], r["review_count"], r["correct"])
          for r in cur.execute(f"SELECT date, new_count, review_count, correct FROM daily_stats"
                               f" WHERE {src_expr}='answers'")}
    legacy_days = {r[0] for r in cur.execute(
        f"SELECT date FROM daily_stats WHERE {src_expr}='legacy'")}
    open_days = {r[0] for r in cur.execute(
        "SELECT DISTINCT date(started_at) FROM study_sessions WHERE ended_at IS NULL")}
    for d, a in ans.items():
        if d in open_days:
            continue  # 进行中的会话尚未结算，跳过
        if d not in ds:
            add("A3_MISSING_DAILY", "error", f"{d}: 有逐卡记录但无每日统计")
        elif ds[d] != a:
            add("A3_MISMATCH", "error", f"{d}: 逐卡{a} ≠ 统计{ds[d]}")

    # A4 已结束且有答题，但从未结算（无台账；旧库可能尚无台账表）
    has_ledger = cur.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='daily_settlements'").fetchone()
    if not has_ledger:
        add("A4_NO_LEDGER_TABLE", "warn", "缺少 daily_settlements 台账表（尚未迁移）")
    for r in (cur.execute(
        "SELECT s.id, s.started_at FROM study_sessions s"
        " WHERE s.ended_at IS NOT NULL"
        "   AND EXISTS(SELECT 1 FROM session_answers a WHERE a.session_id = s.id)"
        "   AND NOT EXISTS(SELECT 1 FROM daily_settlements t WHERE t.session_id = s.id)")
               if has_ledger else ()):
        add("A4_UNSETTLED_SESSION", "warn", f"会话 {r['id']}（{r['started_at']}）已结束但无结算台账")

    # A5 掌握状态非法 / 来源缺失
    for r in cur.execute(
            "SELECT word_id, mastery_state, mastery_src, reps FROM review_state"):
        st = r["mastery_state"]
        if st is not None and st not in VALID_MASTERY:
            add("A5_BAD_MASTERY", "error", f"word {r['word_id']}: mastery_state={st!r}")
        if (r["reps"] or 0) > 0 and not (r["mastery_src"] or ""):
            add("A5_NO_SOURCE", "warn", f"word {r['word_id']}: reps={r['reps']} 但 mastery_src 为空")

    # A6 负数/非法计数
    for r in cur.execute("SELECT date, new_count, review_count, correct, wrong FROM daily_stats"):
        if min(r["new_count"], r["review_count"], r["correct"], r["wrong"]) < 0:
            add("A6_NEGATIVE", "error", f"{r['date']}: 存在负数计数")

    return v


def summary(violations: list[dict]) -> dict:
    return {
        "total": len(violations),
        "errors": sum(1 for v in violations if v["severity"] == "error"),
        "warnings": sum(1 for v in violations if v["severity"] == "warn"),
        "clean": len(violations) == 0,
    }

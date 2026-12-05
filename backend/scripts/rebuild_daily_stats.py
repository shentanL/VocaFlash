# -*- coding: utf-8 -*-
"""按逐卡记录重建每日统计 + 同步结算台账（维护脚本，幂等）。

用途：当 daily_stats 与 session_answers 不一致（历史重复结算、人工修数）时执行。

规则：
- 有逐卡记录的日期：daily_stats = 逐卡聚合，source='answers'
- 无逐卡记录的日期：保留原值，source='legacy'（不可验证，如实标注）
- 结算台账 daily_settlements 全部会话同步为当前逐卡聚合，保证后续结算只写增量

用法（backend/ 下）：
    ./.venv/Scripts/python.exe scripts/rebuild_daily_stats.py [--db path]
"""
import argparse
import os
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

DEFAULT_DB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                          "vocabflash.db")


def rebuild(conn: sqlite3.Connection) -> dict:
    cur = conn.cursor()
    cols = {r[1] for r in cur.execute("PRAGMA table_info(daily_stats)")}
    if "source" not in cols:
        cur.execute("ALTER TABLE daily_stats ADD COLUMN source TEXT DEFAULT 'legacy'")

    rows = cur.execute("""
        SELECT date(answered_at) d,
               SUM(CASE WHEN is_new=1 THEN 1 ELSE 0 END),
               SUM(CASE WHEN is_new=0 THEN 1 ELSE 0 END),
               SUM(CASE WHEN quality>=3 THEN 1 ELSE 0 END),
               SUM(CASE WHEN quality<3 THEN 1 ELSE 0 END)
        FROM session_answers WHERE answered_at <> '' GROUP BY d""").fetchall()
    for d, n, rv, ok, ng in rows:
        cur.execute("""INSERT INTO daily_stats(date,new_count,review_count,correct,wrong,source)
            VALUES(?,?,?,?,?,'answers')
            ON CONFLICT(date) DO UPDATE SET new_count=excluded.new_count,
            review_count=excluded.review_count, correct=excluded.correct,
            wrong=excluded.wrong, source='answers'""",
                    (d, n or 0, rv or 0, ok or 0, ng or 0))
    cur.execute("UPDATE daily_stats SET source='legacy' WHERE source IS NULL OR source=''")

    cur.execute("""
        INSERT INTO daily_settlements(session_id, date, new_count, review_count, correct, wrong)
        SELECT a.session_id, date(a.answered_at),
               SUM(CASE WHEN a.is_new=1 THEN 1 ELSE 0 END),
               SUM(CASE WHEN a.is_new=0 THEN 1 ELSE 0 END),
               SUM(CASE WHEN a.quality>=3 THEN 1 ELSE 0 END),
               SUM(CASE WHEN a.quality<3 THEN 1 ELSE 0 END)
        FROM session_answers a WHERE a.answered_at <> ''
        GROUP BY a.session_id, date(a.answered_at)
        ON CONFLICT(session_id, date) DO UPDATE SET
          new_count=excluded.new_count, review_count=excluded.review_count,
          correct=excluded.correct, wrong=excluded.wrong""")
    conn.commit()
    tot = cur.execute("SELECT COUNT(*), SUM(new_count), SUM(review_count) FROM daily_stats").fetchone()
    led = cur.execute("SELECT COUNT(*) FROM daily_settlements").fetchone()[0]
    return {"days": tot[0], "new": tot[1] or 0, "review": tot[2] or 0, "ledger_rows": led}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=DEFAULT_DB)
    args = ap.parse_args()
    if not os.path.exists(args.db):
        print(f"数据库不存在: {args.db}")
        return 2
    conn = sqlite3.connect(args.db)
    try:
        r = rebuild(conn)
    finally:
        conn.close()
    print(f"重建完成: {r['days']} 天 / 新词 {r['new']} / 复习 {r['review']} / 台账 {r['ledger_rows']} 行")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

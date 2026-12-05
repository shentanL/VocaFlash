# -*- coding: utf-8 -*-
"""V2.1 排序对照模拟（离线、只读、可重复）。

重要边界：这里只模拟**同一候选池在两种排序规则下的顺序差异**，
不声称验证了真实学习效果（那需要长期 A/B 数据）。所有输入来自
数据库快照的只读副本（自动复制到临时文件，绝不改生产库）。

用法：
    ./.venv/Scripts/python.exe scripts/simulate_selection.py [--db path] [--top 50]
输出：artifacts/v21-sim/simulation.json + simulation.md
"""
import argparse
import json
import os
import random
import shutil
import sqlite3
import sys
import tempfile
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

DEFAULT_DB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                          "vocabflash.db")


def _snapshot(path: str) -> str:
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp.close()
    shutil.copyfile(path, tmp.name)
    return tmp.name


def _metrics(conn, now: date, rows: list[dict], top: int) -> dict:
    sel = rows[:top]
    def band(r):
        return conn.execute("SELECT ?",
                            (0 if r["_risk"] < 0.5 else 1 if r["_risk"] < 0.85 else 2,)).fetchone()[0]
    high = sum(1 for r in sel if r["_risk"] < 0.5)
    freq = sum(int(r.get("exam_freq") or 0) for r in sel)
    avg_risk = round(sum(r["_risk"] for r in sel) / len(sel), 4) if sel else None
    return {"n": len(sel), "high_risk": high,
            "high_risk_rate": round(high / len(sel), 4) if sel else None,
            "freq_sum": freq, "avg_risk": avg_risk,
            "ids": [r["id"] for r in sel]}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=DEFAULT_DB)
    ap.add_argument("--top", type=int, default=50)
    args = ap.parse_args()
    if not os.path.exists(args.db):
        print("数据库不存在:", args.db)
        return 2

    from app.db import VocabDB
    from app.core.study import StudyService
    from app.core.quota import calculate_session_quota
    from app.core.scheduler import FlowState, SessionType

    snap = _snapshot(args.db)
    db = VocabDB(snap)
    svc = StudyService(db)
    today = date.today()
    tc = today.isoformat()
    out = {"generated_at": tc, "source": os.path.basename(args.db),
           "note": "只比较排序/配额规则，不评估真实学习效果", "decks": {}, "quota": []}

    for d in db.list_decks():
        did = db._deck_id(d["key"])
        due = db.due_words(did, tc, 400)
        if not due:
            out["decks"][d["key"]] = {"due": 0}
            continue
        rnd = random.Random(tc)
        for r in due:
            r["_jit"] = rnd.random() * 0.005
        old_sorted = sorted(due, key=lambda r: (round(r["_prio"], 4), r["_jit"]))
        new_sorted = sorted(due, key=lambda r: (
            db._risk_band(r["_risk"]), -int(r.get("exam_freq") or 0),
            -int(r.get("_days") or 0), r["_jit"]))
        om, nm = _metrics(db._conn, today, old_sorted, args.top), _metrics(db._conn, today, new_sorted, args.top)
        overlap = len(set(om["ids"]) & set(nm["ids"]))
        out["decks"][d["key"]] = {
            "due": len(due), "pool": db.pool_count(did),
            "old": {k: om[k] for k in ("n", "high_risk", "high_risk_rate", "freq_sum", "avg_risk")},
            "new": {k: nm[k] for k in ("n", "high_risk", "high_risk_rate", "freq_sum", "avg_risk")},
            "overlap": overlap,
            "jaccard": round(overlap / max(1, len(set(om["ids"]) | set(nm["ids"]))), 4),
        }

    learned = db.learned_count()
    for deck in ("zhuanshengben", "zhongkao", "cet4"):
        did = db._deck_id(deck)
        if did is None:
            continue
        for done in (0, 10, 25, 30):
            for flow in (FlowState.NORMAL, FlowState.BOOST, FlowState.COOLDOWN):
                q = calculate_session_quota(
                    deck, SessionType.NORMAL, today_new_count=done,
                    new_pool_remaining=db.new_word_count(did),
                    due_pool_remaining=db.due_count(did, tc),
                    flow=flow, learned=learned)
                out["quota"].append({"deck": deck, "done": done, "flow": flow.value,
                                     "new": q.session_new_quota, "review": q.session_review_quota,
                                     "total": q.round_total, "adj": q.flow_adjustment})

    outdir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                          "artifacts", "v21-sim")
    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(outdir, "simulation.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    lines = ["# V2.1 抽词排序/配额对照模拟", "",
             f"数据源：`{out['source']}`（只读快照）· 生成时间 {tc}", "",
             "> 仅比较同一候选池在旧/新排序规则下的顺序差异，**不声称验证真实学习效果**。", "",
             "## 复习队列 Top N 对照", "",
             "| 词库 | 到期数 | 旧:高危占比 | 新:高危占比 | 旧:频率和 | 新:频率和 | 重合 | Jaccard |",
             "|---|---|---|---|---|---|---|---|"]
    for k, v in out["decks"].items():
        if not v.get("due"):
            lines.append(f"| {k} | 0 | - | - | - | - | - | - |")
            continue
        lines.append(f"| {k} | {v['due']} | {v['old']['high_risk_rate']} | {v['new']['high_risk_rate']} "
                     f"| {v['old']['freq_sum']} | {v['new']['freq_sum']} | {v['overlap']} | {v['jaccard']} |")
    lines += ["", "## 配额矩阵（新规则）", "", "| 词库 | 今日已学新词 | 心流 | 新词 | 复习 | 合计 | 调整 |",
              "|---|---|---|---|---|---|---|"]
    for q in out["quota"]:
        lines.append(f"| {q['deck']} | {q['done']} | {q['flow']} | {q['new']} | {q['review']} "
                     f"| {q['total']} | {q['adj']} |")
    with open(os.path.join(outdir, "simulation.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("输出:", outdir)
    print("\n".join(lines[:14]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

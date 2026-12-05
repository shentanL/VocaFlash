# -*- coding: utf-8 -*-
"""V2.1 抽词对照模拟（12 类场景，只读快照，可重复）。

边界：只比较「同一候选池在旧/新规则下的排序与配额差异」，
不声称验证真实学习效果（那需要长期 A/B 与 7/21 天窗口数据）。
每个场景都在**独立数据库副本**上构造，绝不写生产库。

用法：./.venv/Scripts/python.exe scripts/simulate_v21_scenarios.py
输出：artifacts/v21-sim/simulation.{json,md}
"""
import argparse
import json
import os
import random
import shutil
import sqlite3
import sys
import tempfile
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

DEFAULT_DB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                          "vocabflash.db")
TOP = 50


# ---------- 旧规则（V2.0）复刻，仅供对照 ----------
def legacy_quota(nd, rt, done, pool, flow):
    new = max(0, min(nd - done, pool))
    if flow == "cooldown":
        new = min(new, 2)
    return new, max(0, rt - new)


def legacy_order(rows):
    rnd = random.Random("legacy")
    keyed = [(round(r["_prio"], 4), rnd.random() * 0.005, r) for r in rows]
    keyed.sort(key=lambda x: (x[0], x[1]))
    return [r for _, _, r in keyed]


def new_order(db, rows, seed):
    rnd = random.Random(seed)
    for r in rows:
        r["_jit"] = rnd.random() * 0.005
    return sorted(rows, key=lambda r: (
        db._risk_band(r["_risk"]), -int(r.get("exam_freq") or 0),
        -int(r.get("_days") or 0), r["_jit"]))


def _metrics(rows):
    sel = rows[:TOP]
    if not sel:
        return {"n": 0}
    high = sum(1 for r in sel if r["_risk"] < 0.5)
    return {"n": len(sel), "high_risk": high,
            "high_risk_rate": round(high / len(sel), 4),
            "freq_sum": sum(int(r.get("exam_freq") or 0) for r in sel),
            "avg_risk": round(sum(r["_risk"] for r in sel) / len(sel), 4),
            "ids": [r["id"] for r in sel]}


def _copy(src: str) -> str:
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp.close()
    shutil.copyfile(src, tmp.name)
    return tmp.name


def _order_scenario(name, db, today, extra=None):
    did = db._deck_id("zhuanshengben")
    due = db.due_words(did, today, 400)
    if due:
        old = _metrics(legacy_order([dict(r) for r in due]))
        new = _metrics(new_order(db, [dict(r) for r in due], today))
        jac = round(len(set(old.get("ids", [])) & set(new.get("ids", [])))
                    / max(1, len(set(old.get("ids", [])) | set(new.get("ids", [])))), 4)
    else:
        old = new = {"n": 0}
        jac = None
    return {"scenario": name, "pool": db.pool_count(did),
            "new_pool": db.new_word_count(did), "due": len(due),
            "old": {k: old.get(k) for k in ("n", "high_risk_rate", "freq_sum", "avg_risk")},
            "new": {k: new.get(k) for k in ("n", "high_risk_rate", "freq_sum", "avg_risk")},
            "jaccard": jac, **(extra or {})}


def run(db_path: str) -> dict:
    from app.db import VocabDB
    from app.core.study import StudyService
    from app.core.quota import calculate_session_quota
    from app.core.scheduler import FlowState, SessionType
    from app.core.level import learned_count

    today = date.today().isoformat()
    res = []

    # 1) 真实快照（部分学过）
    db = VocabDB(_copy(db_path))
    res.append(_order_scenario("1_partial_learned(真实快照)", db, today))

    # 2) 全新用户：清空学习历史
    fresh = _copy(db_path)
    con = sqlite3.connect(fresh)
    for t in ("session_answers", "session_cards", "session_retry", "review_state",
              "daily_stats", "daily_settlements", "study_sessions"):
        try:
            con.execute(f"DELETE FROM {t}")
        except sqlite3.Error:
            pass
    con.commit(); con.close()
    db2 = VocabDB(fresh)
    res.append(_order_scenario("2_fresh_user(无历史)", db2, today))

    # 3) 新词池耗尽（真实库专升本已经是二轮）
    db3 = VocabDB(_copy(db_path))
    res.append(_order_scenario("3_new_pool_exhausted", db3, today,
                               {"note": "专升本 core 池全部学过 → round=2"}))

    # 4) 大量到期：300 个已学词改今天到期、低稳定性
    db4 = VocabDB(_copy(db_path))
    db4._execute("""UPDATE review_state SET due_date=?, stability=3.0,
                    mastered=0, mastery_state='learning'
                    WHERE word_id IN (SELECT id FROM words WHERE deck_id=?
                    AND length(word)>=4 LIMIT 300)""",
                 (today, db4._deck_id("zhuanshengben")))
    db4._commit()
    res.append(_order_scenario("4_many_due(300)", db4, today))

    # 5) 大量已掌握老词：300 个 mastered=1 + 60 天前复习
    db5 = VocabDB(_copy(db_path))
    old_day = (date.today() - timedelta(days=60)).isoformat()
    db5._execute("""UPDATE review_state SET mastered=1, mastery_state='long_term',
                    last_review=?, interval_days=30
                    WHERE word_id IN (SELECT id FROM words WHERE deck_id=?
                    AND length(word)>=4 LIMIT 300)""",
                 (old_day, db5._deck_id("zhuanshengben")))
    db5._commit()
    res.append(_order_scenario("5_many_mastered_old", db5, today))

    # 6/7) BOOST / COOLDOWN 配额对照
    db6 = VocabDB(_copy(db_path))
    learned = learned_count(db6)
    for flow, label in ((FlowState.BOOST, "6_boost"), (FlowState.COOLDOWN, "7_cooldown")):
        did = db6._deck_id("zhongkao")
        q = calculate_session_quota("zhongkao", SessionType.NORMAL,
                                    today_new_count=0,
                                    new_pool_remaining=db6.new_word_count(did),
                                    due_pool_remaining=db6.due_count(did, today),
                                    flow=flow, learned=learned)
        on, ore = legacy_quota(30, 100, 0, db6.new_word_count(did),
                               "cooldown" if flow == FlowState.COOLDOWN else "normal")
        res.append({"scenario": label, "deck": "zhongkao",
                    "new_rule": [q.session_new_quota, q.session_review_quota],
                    "old_rule": [on, ore], "flow_adjustment": q.flow_adjustment})

    # 8) 同日多轮：今日已学 20 新词
    did_z = db6._deck_id("zhongkao")
    q = calculate_session_quota("zhongkao", SessionType.NORMAL, today_new_count=20,
                                new_pool_remaining=db6.new_word_count(did_z),
                                due_pool_remaining=db6.due_count(did_z, today),
                                learned=learned)
    on, ore = legacy_quota(30, 100, 20, 10 ** 6, "normal")
    res.append({"scenario": "8_multi_session_same_day", "deck": "zhongkao",
                "new_rule": [q.session_new_quota, q.session_review_quota],
                "old_rule": [on, ore]})

    # 9) 跨词库重复
    dup = db6._query("SELECT COUNT(*) FROM (SELECT LOWER(word) w, COUNT(DISTINCT deck_id) c"
                     " FROM words GROUP BY LOWER(word) HAVING c>1)")[0][0]
    res.append({"scenario": "9_cross_deck_duplicates", "duplicate_words": dup,
                "note": "新词池按词形去重；复习只归 deck_id 最小的库"})

    # 10) 大量未完成卡：昨天结束但 40 张未答
    db10 = VocabDB(_copy(db_path))
    did = db10._deck_id("zhuanshengben")
    y = (date.today() - timedelta(days=1)).isoformat()
    sid = db10.create_session(did, "normal", 0, 40, y + " 10:00:00")
    rows = db10._query("SELECT id FROM words WHERE deck_id=? AND length(word)>=4 LIMIT 40", (did,))
    db10.add_session_cards(sid, [(r[0], 0, i) for i, r in enumerate(rows)])
    db10.end_session(sid, y + " 10:30:00")
    left = db10.last_unfinished_cards(did, today, 50)
    res.append({"scenario": "10_many_unfinished", "unfinished": len(left),
                "note": "续接只取上一场未答卡，且需仍在今日卡组"})

    # 11) 生词本为空 → 睡前回退
    db11 = VocabDB(_copy(db_path))
    db11._execute("UPDATE review_state SET collected=0")
    db11._commit()
    svc = StudyService(db11)
    try:
        bed = svc.start_bedtime_session("zhuanshengben")
        bed_kind, bed_n = bed.get("source_kind"), bed["card_count"]
    except Exception as e:                      # 无候选时提示「今天已清完」
        bed_kind, bed_n = f"none:{type(e).__name__}", 0
    res.append({"scenario": "11_empty_collected_bedtime", "kind": bed_kind, "cards": bed_n})

    # 12) 词层候选不足
    from app.vocab_features import tier_of
    tiers = {"basic": 0, "core": 0, "advanced": 0}
    for (w,) in db6._query("SELECT word FROM words WHERE deck_id=? AND length(word)>=3",
                           (db6._deck_id("zhuanshengben"),)):
        tiers[tier_of(w)] += 1
    res.append({"scenario": "12_tier_shortage", "tier_sizes": tiers,
                "note": "某层不足时按档位顺序补齐"})

    return {"generated_at": today, "source": os.path.basename(db_path),
            "note": "只比较排序/配额规则差异，不评估真实学习效果", "scenarios": res}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=DEFAULT_DB)
    args = ap.parse_args()
    if not os.path.exists(args.db):
        print("数据库不存在:", args.db)
        return 2
    out = run(args.db)
    outdir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                          "artifacts", "v21-sim")
    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(outdir, "simulation.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    lines = ["# V2.1 抽词对照模拟（12 场景）", "",
             f"数据源：`{out['source']}`（只读副本）· {out['generated_at']}", "",
             "> 只比较排序/配额差异，**不声称验证真实学习效果**。", "",
             "| 场景 | 到期 | 旧:高危占比 | 新:高危占比 | 旧:频率和 | 新:频率和 | Jaccard |",
             "|---|---|---|---|---|---|---|"]
    for s in out["scenarios"]:
        if "old" in s:
            lines.append(f"| {s['scenario']} | {s.get('due')} | {s['old'].get('high_risk_rate')} "
                         f"| {s['new'].get('high_risk_rate')} | {s['old'].get('freq_sum')} "
                         f"| {s['new'].get('freq_sum')} | {s.get('jaccard')} |")
    lines += ["", "## 其他场景", ""]
    for s in out["scenarios"]:
        if "old" in s:
            continue
        data = {k: v for k, v in s.items() if k != "scenario"}
        lines.append(f"- **{s['scenario']}**：`{data}`")
    with open(os.path.join(outdir, "simulation.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("输出:", outdir)
    print("\n".join(lines[:20]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

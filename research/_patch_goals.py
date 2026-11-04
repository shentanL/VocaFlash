# -*- coding: utf-8 -*-
p = r'backend/app/routers/path.py'
t = open(p, encoding='utf-8').read()

# 每关加 goal 配置：真实数据达标条件（cur=当前值, need=所需值, unit=单位）
GOALS = {
 1: {"metric": "speak",  "need": 5,  "unit": "次发音跟读"},
 2: {"metric": "words",  "need": 20, "unit": "个核心词已掌握"},
 3: {"metric": "grammar","need": 15, "unit": "道语法答对"},
 4: {"metric": "wrong",  "need": 3,  "unit": "道错题已掌握"},
 5: {"metric": "read",   "need": 15, "unit": "道真题阅读答对"},
 6: {"metric": "cloze",  "need": 15, "unit": "道真题完形/选词/七选五答对"},
 7: {"metric": "self",   "need": 5,  "unit": "次翻译/写作自评"},
 8: {"metric": "total",  "need": 50, "unit": "道真题累计作答"},
}

# 在 STAGES 定义后插入 GOALS 与 status 逻辑
anchor = "# 诊断题：3 词汇 + 4 语法 + 3 阅读/综合（从内置题库稳定抽取）"
add = GOALS_CODE = '''# 每关真实达标条件（量化通关：数据驱动，不再"点一下就过"）
GOALS = {
 1: {"metric": "speak",  "need": 5,  "unit": "次发音跟读"},
 2: {"metric": "words",  "need": 20, "unit": "个核心词已掌握"},
 3: {"metric": "grammar","need": 15, "unit": "道语法答对"},
 4: {"metric": "wrong",  "need": 3,  "unit": "道错题已掌握"},
 5: {"metric": "read",   "need": 15, "unit": "道真题阅读答对"},
 6: {"metric": "cloze",  "need": 15, "unit": "道真题完形/选词/七选五答对"},
 7: {"metric": "self",   "need": 5,  "unit": "次翻译/写作自评"},
 8: {"metric": "total",  "need": 50, "unit": "道真题累计作答"},
}

def _stage_goal(stage_id: int) -> dict:
    return GOALS.get(stage_id, {"metric": "total", "need": 1, "unit": "次"})


@router.get("/status")
def path_status(request: Request):
    """实时聚合每关真实达标数据（量化通关：达标才可打卡推进）。"""
    db = request.app.state.db
    stats = {
        "speak": 0, "words": 0, "grammar": 0, "wrong": 0,
        "read": 0, "cloze": 0, "self": 0, "total": 0,
    }
    try:
        stats["speak"] = db.speak_attempts_total()
    except Exception:
        pass
    try:
        # 核心词掌握：专升本词库中 mastered 的词
        deck_id = db._deck_id("zhuanshengben")
        stats["words"] = db._query(
            "SELECT COUNT(*) FROM review_state rs JOIN words w ON w.id=rs.word_id"
            " WHERE rs.mastered=1 AND w.deck_id=?", (deck_id,)).fetchone()[0]
    except Exception:
        pass
    try:
        g = db.grammar_seen_map()
        stats["grammar"] = sum(c for _s, c in g.values())
    except Exception:
        pass
    try:
        stats["wrong"] = db._query("SELECT COUNT(*) FROM wrong_questions WHERE mastered=1").fetchone()[0]
    except Exception:
        pass
    try:
        ps = db.practice_stats_all()
        stats["read"] = ps.get("reading", {}).get("correct", 0)
        stats["cloze"] = (ps.get("banked", {}).get("correct", 0)
                          + ps.get("cloze", {}).get("correct", 0))
        stats["self"] = (ps.get("translation", {}).get("selfcheck", 0)
                         + ps.get("writing", {}).get("selfcheck", 0)
                         + ps.get("saq", {}).get("selfcheck", 0))
        stats["total"] = sum(v.get("correct", 0) + v.get("wrong", 0) for v in ps.values())
    except Exception:
        pass
    stages_out = []
    for s in STAGES:
        g = _stage_goal(s["id"])
        cur = stats.get(g["metric"], 0)
        stages_out.append({
            "id": s["id"], "title": s["title"],
            "metric": g["metric"], "cur": cur, "need": g["need"],
            "unit": g["unit"], "done": cur >= g["need"],
            "progress": min(1.0, cur / g["need"]) if g["need"] else 0.0,
        })
    return {"stages": stages_out, "stats": stats}


''' + anchor
assert anchor in t
t = t.replace(anchor, add, 1)
open(p, 'w', encoding='utf-8').write(t)
print('goals + status added')

# -*- coding: utf-8 -*-
"""高效背单词引擎（刘晓燕 × 学习科学）。

- 顽固词：睡前 10 分钟只复习最近反复卡住的词（睡眠巩固）
- 故事串：把本组新词编进一个荒诞小故事（刘晓燕式串记）
- 每日计划：晨新词 → 白天复习 → 睡前顽固词 → 次日晨复盘
"""
import datetime
from typing import Optional

# ---------- 顽固词（睡前 10 分钟 / 次日晨复盘） ----------
# 数量可变: 候选有多少练多少, 上限为睡前 10 分钟容量(非固定 10)
BEDTIME_MAX = 10      # 早晚顽固词固定 10 个(时间混搭)
MORNING_MAX = 10      # 晨复盘固定 10 个

def _blocked_sql() -> str:
    """背单词屏蔽条件（与 db.BLOCKED_WORDS 一致）：≤3 字母 + 超基础功能词。"""
    try:
        from ..db import BLOCKED_WORDS
        items = ",".join("'%s'" % w for w in sorted(BLOCKED_WORDS))
        return " AND LENGTH(w.word) >= 4 AND LOWER(w.word) NOT IN (%s)" % items
    except Exception:
        return " AND LENGTH(w.word) >= 4"


def stubborn_words(db, today: str, deck_key: str = "zhuanshengben",
                   limit: Optional[int] = None) -> list[dict]:
    """早晚顽固词(2026-09 算法 v3): 只从生词本(collected=1)抽, 按 FSRS 预测回忆概率 R 升序取前 limit(默认 10)。

    R = 0.9^(距上次复习天数 / stability), R 越低越可能忘 → 越该练(排前);
    从未复习过的生词 R=0(最前)。生词本跨词库, 不依赖当前所选词库。
    """
    limit = limit or 10
    rows = db._query(
        "SELECT w.id, w.word, w.phonetic, w.meaning, w.example, w.example_cn,"
        " COALESCE(r.last_review,''), COALESCE(r.due_date,''), COALESCE(r.stability,0)"
        " FROM words w JOIN review_state r ON r.word_id = w.id"
        " WHERE r.collected = 1 AND COALESCE(r.mastered,0) = 0 AND COALESCE(r.reps,0) > 0" + _blocked_sql())
    items = [{"id": r[0], "word": r[1], "phonetic": r[2] or "", "meaning": r[3] or "",
              "example": r[4] or "", "example_cn": r[5] or "",
              "last_review": r[6] or "", "due_date": r[7] or "",
              "stability": r[8] or 0} for r in rows]
    today_d = datetime.date.fromisoformat(today)
    for it in items:
        s = max(float(it["stability"] or 0), 1.0)
        lr = (it["last_review"] or "")[:10]
        try:
            days = max(0.0, (today_d - datetime.date.fromisoformat(lr)).days)
        except Exception:
            days = 0.0
        it["_r"] = 0.9 ** (days / s)
    items.sort(key=lambda x: (x["_r"], x["word"]))
    for it in items:
        it.pop("_r", None)
    return items[:limit]

def bedtime_fallback_words(db, today: str, deck_key: str = "zhuanshengben",
                           limit: Optional[int] = None) -> list[dict]:
    """睡前回退词(2026-09): 当天没有顽固词时, 睡前清今天到期未复习的词(不学新词)。

    条件: 当前词库 + 学过 + 未掌握 + 已到期(due ≤ today, 白天没清完的) + 非屏蔽词。
    顺序: 逾期越久越靠前。
    """
    did = db._deck_id(deck_key)
    if did is None:
        return []
    rows = db._query(
        """SELECT w.id, w.word, w.phonetic, w.meaning, w.example, w.example_cn,
                  COALESCE(r.due_date,'')
           FROM words w JOIN review_state r ON r.word_id = w.id
           WHERE w.deck_id=? AND COALESCE(r.reps,0) > 0 AND COALESCE(r.mastered,0) = 0
             AND COALESCE(r.due_date,'') <> '' AND r.due_date <= ?
             %s
           ORDER BY r.due_date ASC, w.word""" % (_blocked_sql() + ("" if deck_key == "zhongkao" else db._core_only_cond("w"))),
        (did, today),
    )
    items = [{"id": r[0], "word": r[1], "phonetic": r[2] or "", "meaning": r[3] or "",
              "example": r[4] or "", "example_cn": r[5] or "", "due_date": r[6] or ""}
             for r in rows]
    return items if limit is None else items[:limit]


def bedtime_words_for(db, today: str, deck_key: str = "zhuanshengben",
                      limit: Optional[int] = None) -> tuple:
    """早晚顽固词(共用): 只从生词本抽, 时间最远+最近混搭。

    返回 (words, kind): kind = "stubborn" | "none"。
    """
    words = stubborn_words(db, today, deck_key=deck_key, limit=limit)
    return words, ("stubborn" if words else "none")


# ---------- 每日计划 ----------
def daily_plan(db, today: str, deck_key: str = "zhuanshengben") -> dict:
    """晨新词 → 白天复习 → 睡前顽固词 → 次日晨复盘。顽固词数量可变(见 BEDTIME_MAX)。"""
    import datetime as _dt
    due = db.due_count_by_deck_all() if hasattr(db, "due_count_by_deck_all") else 0
    # 当前词库到期
    did = db._deck_id(deck_key)
    try:
        due_total = db.due_count(did, today) if did else 0
    except Exception:
        due_total = 0
    try:
        new_total = db.new_word_count(did) if did else 0
    except Exception:
        new_total = 0
    stubborn = stubborn_words(db, today, deck_key=deck_key, limit=None)
    bed_words, bed_kind = bedtime_words_for(db, today, deck_key=deck_key, limit=None)
    bed_max = min(len(bed_words), BEDTIME_MAX)
    mom_max = min(len(stubborn), MORNING_MAX)
    bed_done = db.rhythm_done(today, "bedtime") if hasattr(db, "rhythm_done") else False
    mom_done = db.rhythm_done(today, "morning") if hasattr(db, "rhythm_done") else False
    # 今日已学（新词 + 复习）
    stat = db.get_daily_stats(today)
    learned_new = stat["new_count"] if stat else 0
    learned_review = stat["review_count"] if stat else 0
    # 新词阶段必须用词库真实每日配额(专升本是 25), 不能硬编码 5 ——
    # 写死 5 会导致学够 5 个就显示"晨新词已完成", 用户误以为"今天新词已经没了"(2026-10 报)
    try:
        from .level import deck_quota, learned_count as _learned_count
        _new_quota = int(deck_quota(deck_key, _learned_count(db))[0])
    except Exception:
        _new_quota = 5
    _new_quota = max(1, _new_quota)
    stages = [
        {"key": "morning_new", "label": "晨 · 新词", "icon": "🌅",
         "desc": ("大脑最干净，先啃 %d 个新词" % _new_quota) if new_total > 0 else "新词已学完，今天以复习巩固为主",
         "count": min(_new_quota, max(0, new_total)),
         "done": True if new_total <= 0 else learned_new >= _new_quota},
        {"key": "daytime_review", "label": "白天 · 复习", "icon": "☀️",
         "desc": "趁热清到期复习，别攒到晚上", "count": due_total,
         "done": due_total <= 0 or learned_review >= due_total},
        {"key": "bedtime", "label": "睡前 · 顽固词", "icon": "🌙",
         "desc": "只复习今天卡住的词，睡一觉巩固", "count": bed_max,
         "done": bed_done},
        {"key": "morning_recap", "label": "次日 · 晨复盘", "icon": "🌤️",
         "desc": "睡前词过一遍，利用睡眠整合", "count": mom_max,
         "done": mom_done},
    ]
    return {
        "today": today,
        "due_total": due_total,
        "new_total": new_total,
        "learned_new": learned_new,
        "learned_review": learned_review,
        "stubborn_count": bed_max,
        "bedtime_kind": bed_kind,
        "stages": stages,
        "bedtime_done": bed_done,
        "morning_done": mom_done,
    }

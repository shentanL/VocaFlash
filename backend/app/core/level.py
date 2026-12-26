# -*- coding: utf-8 -*-
"""背单词学习等级系统(2026-09): 随累计学词量递进, 每日新词/复习配额逐级上升。

等级由"累计学过词数"(有复习记录的词)驱动; 每级对应每日新词上限 + 复习上限。
效率原则: 新手少量高频(5 新词起步), 熟练后逐步加量(至 30 新词/70 复习),
保持"每天 10-15 分钟"可持续节奏, 一致性 > 数量(调研结论)。
"""
from dataclasses import dataclass

# (升到该级所需累计学词数, 等级名, 每日新词上限, 每日复习上限)
LEVELS = [
    (0,    "L1 起步",  5,  10),
    (30,   "L2 入门",  6,  12),
    (70,   "L3 进阶",  8,  15),
    (120,  "L4 巩固", 10,  20),
    (180,  "L5 提速", 12,  25),
    (260,  "L6 熟练", 15,  30),
    (360,  "L7 冲刺", 18,  40),
    (480,  "L8 高手", 22,  50),
    (620,  "L9 大师", 26,  60),
    (800,  "L10 巅峰", 30, 70),
]


@dataclass
class LevelInfo:
    level: int
    title: str
    learned: int
    new_daily: int
    review_daily: int
    next_threshold: int | None     # 下一级所需学词数(None=满级)
    progress: float                # 当前级内进度 0~1


def level_info(learned: int) -> LevelInfo:
    """由累计学词数计算等级与配额。"""
    lv = 0
    for i, (th, *_rest) in enumerate(LEVELS):
        if learned >= th:
            lv = i
        else:
            break
    th, title, nd, rd = LEVELS[lv]
    nxt = LEVELS[lv + 1][0] if lv + 1 < len(LEVELS) else None
    # 当前级进度: 从本级门槛到下一级门槛
    lo = th
    hi = nxt if nxt is not None else th + 200
    prog = min(1.0, max(0.0, (learned - lo) / max(1, hi - lo)))
    return LevelInfo(level=lv + 1, title=title, learned=learned,
                     new_daily=nd, review_daily=rd,
                     next_threshold=nxt, progress=prog)


def learned_count(db) -> int:
    """累计学过的词数(有复习记录的词, 全库去重；搜索加入 pin 不参与配额爬坡)。"""
    try:
        rows = db._query(
            "SELECT COUNT(DISTINCT r.word_id) FROM review_state r"
            " WHERE r.word_id NOT IN (SELECT word_id FROM learning_pins"
            " WHERE state IN ('pending','active') AND source IN ('search','collect')"
            " AND COALESCE(new_word,0)=1)")
        return rows[0][0] if rows else 0
    except Exception:
        try:
            rows = db._query("SELECT COUNT(DISTINCT word_id) FROM review_state")
            return rows[0][0] if rows else 0
        except Exception:
            return 0


def deck_quota(deck_key: str, learned: int, today=None):
    """按词库的每日配额 (new_daily, review_daily)。

    V3（2026-12-01）唯一事实来源：app/core/plans.py。
    专升本：每日新词上限 30 / 复习上限 70，每轮目标 50（见 plans.round_total）；
    中考/四级：按等级递进(L10 = 新30/复70)。
    """
    from .plans import daily_quotas
    return daily_quotas(deck_key, learned)

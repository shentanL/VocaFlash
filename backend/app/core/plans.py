# -*- coding: utf-8 -*-
"""V3 配额唯一配置源（2026-12-01，阶段 B3）。

历史上配额常量散落在 level.py / study.py 三处，注释互相矛盾（「专升本一轮 100」
vs 实际 `_total_target=50`）。本模块成为唯一事实来源；数值完全沿用用户既定设定，
不做任何改动：

- 专升本：每日新词上限 30、每日复习上限 70、**每轮目标 50**（用户拍板）
- 中考 / 四级：按学习等级配额（level_info 的 new_daily/review_daily），每轮目标 = 新+复
"""
from .level import level_info

# deck_key -> 计划。level_based=True 时读等级配额。
DECK_PLANS = {
    "zhuanshengben": {"new_daily": 30, "review_daily": 70, "round_total": 50,
                      "level_based": False},
    "zhongkao": {"level_based": True},
    "cet4": {"level_based": True},
}


def daily_quotas(deck_key: str, learned: int) -> tuple[int, int]:
    """(每日新词上限, 每日复习上限)。"""
    plan = DECK_PLANS.get(deck_key, {"level_based": True})
    if plan.get("level_based"):
        li = level_info(learned)
        return li.new_daily, li.review_daily
    return plan["new_daily"], plan["review_daily"]


def round_total(deck_key: str, learned: int) -> int:
    """每轮目标张数（一轮 = 新词 + 复习的上限）。"""
    plan = DECK_PLANS.get(deck_key, {"level_based": True})
    if not plan.get("level_based") and "round_total" in plan:
        return plan["round_total"]
    nd, rd = daily_quotas(deck_key, learned)
    return nd + rd

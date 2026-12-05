# -*- coding: utf-8 -*-
"""一意多词训练服务(2026-09): 同一中文义项对应多个英文词, 按词数由少到多、词由简到难训练。

周期累加: 每完成 21 天(累计完成次数 // 21)为一个周期, 每周期解锁多一层词数——
第 0 周期只练 2 词组, 第 1 周期 2~3 词组, 第 N 周期 2~(N+2) 词组。
"""
import json
from pathlib import Path

from .multiclass import multiclass

_GROUPS = None


def _groups() -> list[dict]:
    global _GROUPS
    if _GROUPS is None:
        p = Path(__file__).parent.parent / "data" / "synonym_groups.json"
        _GROUPS = json.loads(p.read_text(encoding="utf-8"))["groups"]
    return _GROUPS


def all_groups() -> list[dict]:
    """全部同义词组（复习队列干扰控制用：同义/近义词不相邻）。"""
    return list(_groups())


def today_groups(done_count: int) -> list[dict]:
    """一天一次; 基础每次 5 组, 每 21 天自动累加 1 组。

    组间按词数由少到多、组内词由简到难(数据已排序); 按完成次数轮换不同组。
    """
    groups = _groups()
    per_day = 5 + (done_count // 21)      # 基础 5 组, 21 天一个周期自动 +1 组
    if not groups:
        return []
    start = (done_count * per_day) % len(groups)
    seen, out = set(), []
    for i in range(len(groups)):
        g = groups[(start + i) % len(groups)]
        if g["sense"] in seen:
            continue
        seen.add(g["sense"])
        g = dict(g)
        g["word_mc"] = {w: multiclass(w) for w in g.get("words", []) if multiclass(w)}
        out.append(g)
        if len(out) >= per_day:
            break
    return out

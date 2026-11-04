# -*- coding: utf-8 -*-
"""SM-2 间隔重复算法（SuperMemo-2 经典实现）。
返回下一次复习需要的间隔、复习次数与新的难度系数。
"""

EASE_MIN = 1.3
DEFAULT_EASE = 2.5


def sm2_review(quality: int, n: int, interval: int, ease: float) -> dict:
    """按答题质量评分更新记忆状态。

    Args:
        quality: 0-5 分（0=完全忘记, 3=勉强想起, 5=完美）
        n: 连续答对次数
        interval: 当前复习间隔（天）
        ease: 当前难度系数（EF, >= 1.3）
    Returns:
        {"interval_days": int, "n": int, "ease": float}
    """
    if not 0 <= quality <= 5:
        raise ValueError(f"quality must be 0-5, got {quality}")
    if ease < EASE_MIN:
        ease = EASE_MIN

    # 间隔计算：首次 1 天，第二次 6 天，之后 间隔×难度
    if quality >= 3:
        if n == 0:
            new_interval = 1
        elif n == 1:
            new_interval = 6
        else:
            new_interval = round(interval * ease)
        new_n = n + 1
    else:
        # 低分：遗忘，重置进度，次日重学
        new_interval = 1
        new_n = 0

    # 难度系数更新（SM-2 公式），下限 1.3
    new_ease = ease + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02))
    new_ease = max(EASE_MIN, new_ease)

    return {"interval_days": new_interval, "n": new_n, "ease": round(new_ease, 3)}

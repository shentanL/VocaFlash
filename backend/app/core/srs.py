# -*- coding: utf-8 -*-
"""FSRS 间隔重复调度器（Anki 现代算法，py-fsrs 6.x 封装）。

相对旧 SM-2 的优势（FSRS 官方基于约 7 亿次真实复习训练数据）：
- 每个单词独立建模「稳定性 stability + 难度 difficulty」，而非单一 ease 系数
- 同一记忆保留率下，复习量平均减少 20~30%，记得更牢、花的时间更少
- 学习/复习/重学三状态 + 目标保留率(默认 90%)，更贴合真实遗忘曲线
"""
import datetime

from fsrs import Scheduler, Card, Rating

DEFAULT_RETENTION = 0.9  # 目标记忆保留率（Anki 官方推荐值）
_scheduler = Scheduler(desired_retention=DEFAULT_RETENTION,
                       learning_steps=(), relearning_steps=(),
                       enable_fuzzing=False)  # 确定性调度：间隔可预期、可测试


def _rating(quality: int) -> Rating:
    """0-5 分 → FSRS 四级评分：
    0-1=忘记(Again) 2=勉强(Hard) 3-4=认识(Good) 5=完美(Easy)
    """
    if quality <= 1:
        return Rating.Again
    if quality == 2:
        return Rating.Hard
    if quality <= 4:
        return Rating.Good
    return Rating.Easy


def _to_dt(date_str: str, fallback: datetime.date) -> datetime.datetime:
    """把 ISO 日期还原成当天 0 点（UTC），用于重建 FSRS Card。"""
    if not date_str:
        return datetime.datetime(fallback.year, fallback.month, fallback.day,
                                 tzinfo=datetime.timezone.utc)
    d = datetime.date.fromisoformat(str(date_str)[:10])
    return datetime.datetime(d.year, d.month, d.day, tzinfo=datetime.timezone.utc)


def review(state: dict | None, quality: int, today: datetime.date) -> dict:
    """把单词的复习状态过一遍 FSRS，返回新的调度结果。

    Args:
        state: review_state 行（含 stability/difficulty/fsrs_state/fsrs_step/
               last_review/due_date/word_id/reps/lapses），新词传 None。
        quality: 0-5 分。
        today: 本次复习发生的日期。
    Returns:
        {"interval_days", "due_date", "stability", "difficulty", "fsrs_state",
         "fsrs_step", "reps", "lapses", "last_review"}
    """
    now = datetime.datetime(today.year, today.month, today.day,
                            tzinfo=datetime.timezone.utc)
    prev_state = int((state or {}).get("fsrs_state") or 1)
    prev_reps = int((state or {}).get("reps") or 0)
    prev_lapses = int((state or {}).get("lapses") or 0)

    if state and state.get("stability") is not None:
        due_dt = _to_dt(state.get("due_date"), today)
        last_dt = _to_dt(state.get("last_review"), today)
        card = Card.from_dict({
            "card_id": int(state.get("word_id") or 0),
            "state": prev_state,
            "step": int(state.get("fsrs_step") or 0),
            "stability": float(state["stability"]),
            "difficulty": float(state.get("difficulty") or 0),
            "due": due_dt.isoformat(),
            "last_review": last_dt.isoformat(),
        })
    else:
        card = Card(card_id=int((state or {}).get("word_id") or 0))

    rating = _rating(quality)
    new_card, _log = _scheduler.review_card(card, rating, now)

    # 遗忘次数：从「复习态」被打回「重学态」记一次 lapse
    lapses = prev_lapses + (1 if rating == Rating.Again and prev_state == 2 else 0)
    due_date = new_card.due.date().isoformat()
    return {
        "interval_days": max(0, (new_card.due.date() - today).days),
        "due_date": due_date,
        "stability": round(float(new_card.stability or 0), 4),
        "difficulty": round(float(new_card.difficulty or 0), 4),
        "fsrs_state": int(new_card.state),
        "fsrs_step": int(getattr(new_card, "step", 0) or 0),
        "reps": prev_reps + 1,
        "lapses": lapses,
        "last_review": today.isoformat(),
    }


def retrievability(state: dict | None, today: datetime.date) -> float | None:
    """用当前安装的 FSRS 库计算可提取性（F1：不再手写旧曲线）。

    state 为 review_state 行；没有 stability/last_review 时返回 None。
    """
    if not state:
        return None
    try:
        stability = float(state.get("stability") or 0)
    except (TypeError, ValueError):
        return None
    if stability <= 0 or not state.get("last_review"):
        return None
    try:
        due_dt = _to_dt(state.get("due_date"), today)
        last_dt = _to_dt(state.get("last_review"), today)
        card = Card.from_dict({
            "card_id": int(state.get("word_id") or 0),
            "state": int(state.get("fsrs_state") or 1),
            "step": int(state.get("fsrs_step") or 0),
            "stability": stability,
            "difficulty": float(state.get("difficulty") or 0),
            "due": due_dt.isoformat(),
            "last_review": last_dt.isoformat(),
        })
        now = datetime.datetime(today.year, today.month, today.day,
                                tzinfo=datetime.timezone.utc)
        return round(float(_scheduler.get_card_retrievability(card, now)), 6)
    except Exception:
        return None

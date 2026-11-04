# -*- coding: utf-8 -*-
"""ADHD 对症学习调度器。

设计原则（针对 ADHD）:
- 短会话: 默认会话 15 张卡封顶，5-7 分钟内完成，有明确结束点
- 微学习: 2 分钟模式只复习 3 张卡，降低启动门槛（对抗拖延）
- 心流调节: 连续答对(BOOST) → 新词+2 趁热打铁；连续答错(COOLDOWN) → 降量+提示休息
- 复习优先: 到期的旧词永远排在学新词前面
"""
from enum import Enum


class SessionType(str, Enum):
    NORMAL = "normal"   # 标准短会话
    MICRO = "micro"     # 2 分钟微学习
    SPELLING = "spelling"  # 拼写训练（听音写词，借鉴「不背单词」）
    BEDTIME = "bedtime" # 睡前 10 分钟：只复习顽固词（睡眠巩固）
    MORNING = "morning" # 次日晨复盘：快速回忆睡前顽固词（睡眠整合）


class FlowState(str, Enum):
    NORMAL = "normal"
    BOOST = "boost"         # 心流：连续答对，状态好
    COOLDOWN = "cooldown"   # 连续答错，需要降量休息


NEW_WORDS_DEFAULT = 5   # 每次会话默认新词数
REVIEW_CAP = 12         # 复习上限（控制会话时长，可随新词量动态）
REVIEW_CAP_MIN = 5      # 复习下限（再少也保证能清部分积压）
MICRO_CARDS = 3         # 微学习卡数
FLOW_BOOST_EXTRA = 2    # 心流奖励新词数
COOLDOWN_NEW_WORDS = 2  # 降量后新词数
STREAK_FOR_BOOST = 3    # 连续答对 N 次进入心流
MISTAKES_FOR_COOLDOWN = 2  # 连续答错 N 次进入降量


def build_session_plan(
    session_type: SessionType,
    due_count: int,
    new_available: int,
    flow: FlowState = FlowState.NORMAL,
    new_target: int = NEW_WORDS_DEFAULT,
    review_cap: int = REVIEW_CAP,
) -> dict:
    """计算一次学习会话的卡组构成。

    new_target/review_cap 由学习等级配额传入(2026-09 等级递进);
    缺省用 ADHD 短会话默认(5 新词/12 复习)。
    Returns:
        {"new_words", "review_words", "total_cards", "suggest_break"}
    """
    if session_type == SessionType.SPELLING:
        # 拼写训练：只练"出现过的词"（学过的），绝不引入新词（2026-09 用户要求）。
        # 目标 20 张：到期词优先，不足由已学未到期词补足（study 层补，此处给目标）。
        return {
            "new_words": 0,
            "review_words": 20,
            "total_cards": min(due_count, 20),
            "suggest_break": False,
        }

    if session_type == SessionType.MICRO:
        review = min(due_count, MICRO_CARDS)
        # 复习不足 3 张时用新词补齐，保证微学习永远有卡可学
        new = min(MICRO_CARDS - review, new_available)
        return {
            "new_words": new,
            "review_words": review,
            "total_cards": review + new,
            "suggest_break": False,
        }

    # 复习量动态：随新词量行进，但上下限保持短会话；上限按等级配额
    new = new_target
    if flow == FlowState.BOOST:
        new += FLOW_BOOST_EXTRA
    elif flow == FlowState.COOLDOWN:
        new = COOLDOWN_NEW_WORDS
    new = min(new, new_available)
    review = min(due_count, max(REVIEW_CAP_MIN, min(review_cap, new * 2 + 3)))
    review = min(due_count, review)

    return {
        "new_words": new,
        "review_words": review,
        "total_cards": new + review,
        "suggest_break": flow == FlowState.COOLDOWN,
        "due_remaining": max(0, due_count - review),
    }

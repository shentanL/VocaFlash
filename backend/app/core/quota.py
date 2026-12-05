# -*- coding: utf-8 -*-
"""抽词配额唯一决策函数（V2.1，2026-12-05）。

目标：把「每日配额 / 今日已完成 / 本轮额度 / 心流修正」拆开算清楚，
避免 BOOST / COOLDOWN 在 scheduler、level、study 三处重复生效。

业务语义（审计结论，保持现有产品行为）：
- daily_new_target：每日新词**硬上限**（跨轮累计扣减）。
- daily_review_target：等级/词库给出的**单轮复习基准**；产品允许一天多轮复习，
  因此它不是「每日复习硬上限」（首页与学习页展示的是每轮目标）。
- round_total：每轮总卡数（专升本 50，中考/四级 = 新+复）。
- flow：
    * BOOST   → 本轮新词 +FLOW_BOOST_EXTRA，但**不得超过每日剩余**；
    * COOLDOWN→ 本轮新词压到 COOLDOWN_NEW_WORDS（单一位置生效，不再额外降难度档）。
"""
from __future__ import annotations

from dataclasses import dataclass, asdict

from .level import level_info
from .plans import daily_quotas, round_total
from .scheduler import (COOLDOWN_NEW_WORDS, FLOW_BOOST_EXTRA, FlowState,
                        SessionType)

QUOTA_RULE_VERSION = "2.1"


@dataclass
class SessionQuota:
    daily_new_target: int
    daily_review_target: int
    today_new_completed: int
    today_formal_review_completed: int
    today_extra_practice_count: int
    new_words_remaining: int
    review_words_remaining: int
    session_new_quota: int
    session_review_quota: int
    round_total: int
    flow_adjustment: int
    quota_policy: str

    def to_dict(self) -> dict:
        return asdict(self)


def calculate_session_quota(
    deck_key: str,
    session_type: SessionType,
    *,
    today_new_count: int = 0,
    today_formal_review_count: int = 0,
    today_extra_practice_count: int = 0,
    new_pool_remaining: int = 0,
    due_pool_remaining: int = 0,
    flow: FlowState = FlowState.NORMAL,
    learned: int = 0,
) -> SessionQuota:
    """统一计算本轮配额（唯一入口）。

    today_formal_review_count / today_extra_practice_count 只用于**观测与统计**
    （复习不是每日硬上限，见模块 docstring），不参与裁剪 session_review_quota。
    """
    nd, rd = daily_quotas(deck_key, learned)
    rt = round_total(deck_key, learned)
    policy = "per_round_review" if deck_key in ("zhuanshengben", "zhongkao", "cet4") else "default"

    if session_type == SessionType.SPELLING:
        # 拼写训练：不学新词，20 张（复习基准不限制拼写练习）
        return SessionQuota(
            daily_new_target=0, daily_review_target=20,
            today_new_completed=today_new_count,
            today_formal_review_completed=today_formal_review_count,
            today_extra_practice_count=today_extra_practice_count,
            new_words_remaining=0, review_words_remaining=due_pool_remaining,
            session_new_quota=0, session_review_quota=20,
            round_total=20, flow_adjustment=0, quota_policy=policy)

    if session_type == SessionType.MICRO:
        review = min(due_pool_remaining, 3)
        new = min(3 - review, new_pool_remaining,
                  max(0, nd - today_new_count))
        return SessionQuota(
            daily_new_target=nd, daily_review_target=rd,
            today_new_completed=today_new_count,
            today_formal_review_completed=today_formal_review_count,
            today_extra_practice_count=today_extra_practice_count,
            new_words_remaining=max(0, nd - today_new_count),
            review_words_remaining=due_pool_remaining,
            session_new_quota=new, session_review_quota=review,
            round_total=new + review, flow_adjustment=0, quota_policy=policy)

    # 标准会话
    remaining = max(0, nd - today_new_count)
    base_new = min(remaining, new_pool_remaining)
    adj = 0
    if flow == FlowState.BOOST:
        # 必须同时受「每日剩余」和「新词池剩余」约束（池空时 +2 会把复习位虚报成新词）
        boosted = min(remaining, new_pool_remaining, base_new + FLOW_BOOST_EXTRA)
        adj = boosted - base_new
        base_new = boosted
    elif flow == FlowState.COOLDOWN:
        capped = min(base_new, COOLDOWN_NEW_WORDS)
        adj = capped - base_new          # 负数
        base_new = capped

    review = max(0, rt - base_new)
    return SessionQuota(
        daily_new_target=nd, daily_review_target=rd,
        today_new_completed=today_new_count,
        today_formal_review_completed=today_formal_review_count,
        today_extra_practice_count=today_extra_practice_count,
        new_words_remaining=remaining, review_words_remaining=due_pool_remaining,
        session_new_quota=base_new, session_review_quota=review,
        round_total=base_new + review, flow_adjustment=adj, quota_policy=policy)

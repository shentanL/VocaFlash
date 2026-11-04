# -*- coding: utf-8 -*-
"""SM-2 间隔重复算法 + ADHD 学习调度器 测试。
canonical: python -m unittest discover -s tests -p "test_*.py"
"""
import unittest

from app.core.sm2 import sm2_review, EASE_MIN, DEFAULT_EASE
from app.core.scheduler import build_session_plan, SessionType, FlowState
from datetime import date

from app.core.srs import review as srs_review


class TestFSRS(unittest.TestCase):
    """FSRS（Anki 现代算法）封装：评分映射 + 间隔增长 + 遗忘重置 + 状态持久化。"""

    def test_first_good_schedules_in_two_days(self):
        r = srs_review(None, 4, date(2026, 8, 18))
        self.assertEqual(r["due_date"], "2026-08-20")
        self.assertEqual(r["fsrs_state"], 2)   # 直接进入 Review 态
        self.assertEqual(r["reps"], 1)
        self.assertGreater(r["stability"], 0)

    def test_good_reviews_extend_intervals(self):
        state, today = None, date(2026, 8, 18)
        intervals = []
        for _ in range(4):
            r = srs_review(state, 4, today)
            state = r
            today = date.fromisoformat(r["due_date"])
            intervals.append(r["interval_days"])
        self.assertGreater(intervals[1], intervals[0])
        self.assertGreater(intervals[3], intervals[1])
        self.assertGreater(state["stability"], intervals[0])

    def test_again_resets_interval_and_counts_lapse(self):
        r1 = srs_review(None, 4, date(2026, 8, 18))
        r2 = srs_review(r1, 1, date.fromisoformat(r1["due_date"]))
        self.assertLess(r2["interval_days"], r1["interval_days"])
        self.assertEqual(r2["lapses"], 1)
        self.assertLess(r2["stability"], r1["stability"])

    def test_quality_mapping_again_hard_good_easy(self):
        today = date(2026, 8, 18)
        r_again = srs_review(None, 0, today)
        r_hard = srs_review(None, 2, today)
        r_good = srs_review(None, 4, today)
        r_easy = srs_review(None, 5, today)
        self.assertLessEqual(r_again["interval_days"], r_hard["interval_days"])
        self.assertLessEqual(r_hard["interval_days"], r_good["interval_days"])
        self.assertLessEqual(r_good["interval_days"], r_easy["interval_days"])

    def test_state_roundtrip_persists(self):
        """第二次复习要基于第一次的状态继续（不是从头算）。"""
        r1 = srs_review(None, 4, date(2026, 8, 18))
        r2 = srs_review(r1, 4, date.fromisoformat(r1["due_date"]))
        # 基于稳定性的第二次间隔应明显大于第一次
        self.assertGreater(r2["interval_days"], r1["interval_days"])
        self.assertEqual(r2["reps"], 2)


class TestSM2(unittest.TestCase):
    """SM-2 核心: 间隔计算 + 难度系数更新 + 重置规则"""

    def test_first_review_interval_is_one_day(self):
        s = sm2_review(quality=4, n=0, interval=0, ease=DEFAULT_EASE)
        self.assertEqual(s["interval_days"], 1)
        self.assertEqual(s["n"], 1)

    def test_second_review_interval_is_six_days(self):
        s = sm2_review(quality=4, n=1, interval=1, ease=DEFAULT_EASE)
        self.assertEqual(s["interval_days"], 6)
        self.assertEqual(s["n"], 2)

    def test_third_review_interval_multiplies_by_ease(self):
        s = sm2_review(quality=5, n=2, interval=6, ease=2.5)
        self.assertEqual(s["interval_days"], 15)  # 6 * 2.5

    def test_low_rating_resets_to_one_day(self):
        s = sm2_review(quality=2, n=5, interval=30, ease=2.5)
        self.assertEqual(s["interval_days"], 1)
        self.assertEqual(s["n"], 0)

    def test_ease_increases_for_perfect_rating(self):
        s = sm2_review(quality=5, n=0, interval=0, ease=2.5)
        self.assertGreater(s["ease"], 2.5)

    def test_ease_decreases_for_mediocre_rating(self):
        s = sm2_review(quality=3, n=0, interval=0, ease=2.5)
        self.assertLess(s["ease"], 2.5)

    def test_ease_never_below_floor(self):
        s = sm2_review(quality=0, n=0, interval=0, ease=1.3)
        self.assertGreaterEqual(s["ease"], EASE_MIN)

    def test_low_quality_resets_ease_floor_kept(self):
        s = sm2_review(quality=2, n=2, interval=6, ease=1.3)
        self.assertEqual(s["ease"], 1.3)


class TestAdhdScheduler(unittest.TestCase):
    """ADHD 对症调度: 短会话配额 + 心流调节 + 微学习"""

    def test_normal_session_quota_5_new_10_review(self):
        plan = build_session_plan(SessionType.NORMAL, due_count=10, new_available=50)
        self.assertEqual(plan["new_words"], 5)
        self.assertEqual(plan["review_words"], 10)
        self.assertEqual(plan["total_cards"], 15)

    def test_normal_session_caps_review_dynamic(self):
        """复习量动态：随新词量行进（new*2+3），上限 REVIEW_CAP=12，并报告积压。"""
        plan = build_session_plan(SessionType.NORMAL, due_count=99, new_available=50)
        self.assertEqual(plan["new_words"], 5)
        self.assertEqual(plan["review_words"], 12)
        self.assertEqual(plan["total_cards"], 17)
        self.assertEqual(plan["due_remaining"], 99 - 12)
        # 心流（7 新词）不超上限
        plan2 = build_session_plan(SessionType.NORMAL, due_count=99, new_available=50,
                                  flow=FlowState.BOOST)
        self.assertEqual(plan2["review_words"], 12)

    def test_micro_session_is_3_cards(self):
        plan = build_session_plan(SessionType.MICRO, due_count=10, new_available=50)
        self.assertEqual(plan["total_cards"], 3)
        self.assertEqual(plan["review_words"], 3)
        self.assertEqual(plan["new_words"], 0)

    def test_micro_session_fits_two_minutes(self):
        plan = build_session_plan(SessionType.MICRO, due_count=2, new_available=50)
        self.assertEqual(plan["review_words"], 2)  # 有多少到期就复习多少

    def test_flow_boost_grants_extra_new_words_after_streak(self):
        plan = build_session_plan(SessionType.NORMAL, due_count=5, new_available=50,
                                  flow=FlowState.BOOST)
        self.assertEqual(plan["new_words"], 7)  # 5 + 2 心流奖励

    def test_cooldown_after_repeated_mistakes(self):
        plan = build_session_plan(SessionType.NORMAL, due_count=5, new_available=50,
                                  flow=FlowState.COOLDOWN)
        self.assertEqual(plan["new_words"], 2)  # 答错降量
        self.assertTrue(plan["suggest_break"])  # 提示休息

    def test_new_word_limit_respected(self):
        plan = build_session_plan(SessionType.NORMAL, due_count=0, new_available=3)
        self.assertEqual(plan["new_words"], 3)
        self.assertEqual(plan["total_cards"], 3)

    def test_due_review_prioritized_over_new_words(self):
        plan = build_session_plan(SessionType.NORMAL, due_count=8, new_available=50)
        self.assertEqual(plan["review_words"], 8)
        self.assertEqual(plan["new_words"], 5)


if __name__ == "__main__":
    unittest.main()

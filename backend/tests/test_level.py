# -*- coding: utf-8 -*-
"""学习等级递进系统测试(2026-09)。"""
import unittest

from app.core.level import level_info, learned_count
from app.core.scheduler import build_session_plan, SessionType, FlowState


class TestLevel(unittest.TestCase):
    def test_l1_start(self):
        li = level_info(0)
        self.assertEqual(li.level, 1)
        self.assertEqual(li.new_daily, 5)
        self.assertEqual(li.review_daily, 10)
        self.assertEqual(li.title, "L1 起步")

    def test_l2_at_30(self):
        li = level_info(30)
        self.assertEqual(li.level, 2)
        self.assertEqual(li.new_daily, 6)
        self.assertEqual(li.review_daily, 12)

    def test_l3_at_70(self):
        li = level_info(70)
        self.assertEqual(li.level, 3)
        self.assertEqual(li.new_daily, 8)

    def test_l8_at_480(self):
        li = level_info(480)
        self.assertEqual(li.level, 8)
        self.assertEqual(li.new_daily, 22)
        self.assertEqual(li.review_daily, 50)

    def test_l10_max(self):
        li = level_info(5000)
        self.assertEqual(li.level, 10)
        self.assertEqual(li.new_daily, 30)
        self.assertEqual(li.review_daily, 70)
        self.assertIsNone(li.next_threshold)

    def test_progress_between_levels(self):
        li = level_info(50)   # L2(30) 与 L3(70) 之间
        self.assertEqual(li.level, 2)
        self.assertTrue(0 < li.progress < 1)

    def test_plan_uses_level_quota(self):
        # 等级配额 new_target=12/review_cap=25 应生效(不再固定 5/12)
        plan = build_session_plan(SessionType.NORMAL, due_count=40, new_available=50,
                                  new_target=12, review_cap=25)
        self.assertEqual(plan["new_words"], 12)
        self.assertLessEqual(plan["review_words"], 25)
        # 默认仍 5/12(兼容旧调用)
        plan2 = build_session_plan(SessionType.NORMAL, due_count=40, new_available=50)
        self.assertEqual(plan2["new_words"], 5)
        self.assertLessEqual(plan2["review_words"], 12)

    def test_flow_boost_over_quota(self):
        plan = build_session_plan(SessionType.NORMAL, due_count=40, new_available=50,
                                  flow=FlowState.BOOST, new_target=10, review_cap=20)
        self.assertEqual(plan["new_words"], 12)   # BOOST +2

    def test_deck_quota_level_progression(self):
        """专升本固定 30:70(新学30+复习70=一轮100); 中考/四级按等级递进。"""
        from app.core.level import deck_quota
        self.assertEqual(deck_quota("zhuanshengben", 0), (30, 70))    # 专升本固定 新学30+复习70
        self.assertEqual(deck_quota("zhuanshengben", 800), (30, 70))  # 专升本不随等级变
        self.assertEqual(deck_quota("zhongkao", 180), (12, 25))       # L5
        self.assertEqual(deck_quota("zhongkao", 800), (30, 70))       # L10 巅峰
        self.assertEqual(deck_quota("cet4", 800), (30, 70))


if __name__ == "__main__":
    unittest.main()

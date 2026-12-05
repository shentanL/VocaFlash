# -*- coding: utf-8 -*-
"""V3 配额唯一配置源测试（阶段 B3）。数值 = 用户既定设定，不得改变。"""
import unittest
from app.core.plans import daily_quotas, round_total
from app.core.level import deck_quota


class TestPlans(unittest.TestCase):
    def test_zhuanshengben_fixed(self):
        self.assertEqual(deck_quota("zhuanshengben", 0), (30, 70))
        self.assertEqual(deck_quota("zhuanshengben", 9999), (30, 70))
        self.assertEqual(round_total("zhuanshengben", 0), 50)
        self.assertEqual(round_total("zhuanshengben", 9999), 50)

    def test_zhongkao_level_based(self):
        self.assertEqual(deck_quota("zhongkao", 0), (5, 10))       # L1
        self.assertEqual(deck_quota("zhongkao", 800), (30, 70))    # L10
        self.assertEqual(round_total("zhongkao", 0), 15)           # 5+10
        self.assertEqual(round_total("zhongkao", 800), 100)        # 30+70

    def test_cet4_level_based(self):
        self.assertEqual(round_total("cet4", 120), 30)             # L4: 10+20

    def test_daily_quotas_known_keys(self):
        for k in ("zhuanshengben", "zhongkao", "cet4"):
            nd, rd = daily_quotas(k, 5000)
            self.assertGreaterEqual(nd, 0)
            self.assertGreaterEqual(rd, 0)


if __name__ == "__main__":
    unittest.main()

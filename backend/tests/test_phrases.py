# -*- coding: utf-8 -*-
"""固定搭配学习计划测试(2026-09): 周递增配额 + 今日计划 + FSRS 间隔重复。"""
import os
import tempfile
import unittest

from app.core.phrases import per_day, today_plan, review
from app.db import VocabDB


class TestPhrasePerDay(unittest.TestCase):
    def test_week_progression(self):
        self.assertEqual(per_day(0), 5)    # 第1周
        self.assertEqual(per_day(6), 5)    # 第1周末
        self.assertEqual(per_day(7), 6)    # 第2周
        self.assertEqual(per_day(13), 6)
        self.assertEqual(per_day(14), 7)   # 第3周
        self.assertEqual(per_day(21), 8)   # 第4周
        self.assertEqual(per_day(100), 8)  # 封顶


class TestPhrasePlan(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self.tmp.close()
        self.db = VocabDB(self.tmp.name)
        self.addCleanup(self._clean)

    def _clean(self):
        self.db.close()
        os.unlink(self.tmp.name)

    def test_today_plan_returns_cards(self):
        plan = today_plan(self.db, "2026-09-18")
        self.assertEqual(plan["per_day"], 5)
        self.assertGreater(len(plan["cards"]), 0)
        self.assertLessEqual(len(plan["cards"]), 5)
        c = plan["cards"][0]
        self.assertIn("phrase", c)
        self.assertIn("meaning", c)
        # 卡片带详细讲解字段(例句/用法/辨析可能因短语而异, 但字段必须存在)
        for f in ("examples", "en_examples", "synonyms", "usage", "diff"):
            self.assertIn(f, c)

    def test_review_marks_learned(self):
        """答对/答错都标记学过(固定搭配无复习机制)。"""
        st = review(self.db, "make up for", True, "2026-09-18")
        self.assertEqual(st["reps"], 1)
        st2 = review(self.db, "make up for", False, "2026-09-18")
        self.assertEqual(st2["reps"], 2)   # 只计数, 无间隔

    def test_learned_not_in_plan(self):
        """学过的搭配不再出现在今日计划(无复习, 不回头)。"""
        review(self.db, "make up for", True, "2026-09-18")
        plan = today_plan(self.db, "2026-09-18")
        phrases = [c["phrase"] for c in plan["cards"]]
        self.assertNotIn("make up for", phrases)
        self.assertEqual(len(plan["cards"]), plan["per_day"])

    def test_plan_all_new_no_review(self):
        """今日计划全是未学的新搭配, 无复习字段。"""
        plan = today_plan(self.db, "2026-09-18")
        self.assertEqual(plan["per_day"], 5)
        self.assertEqual(len(plan["cards"]), 5)
        self.assertNotIn("review_count", plan)   # 无复习机制
        self.assertNotIn("due_count", plan)


class TestPhraseDifficulty(unittest.TestCase):
    def test_simple_before_complex(self):
        from app.core.phrases import _difficulty
        # 基础动词短语(0) < 含 sb 补语(3+) < 句式类(含 sb+to do+句式+长度)
        self.assertLess(_difficulty("make up", "动词短语"), _difficulty("tell sb to do sth", "动词+sb+to do"))
        self.assertLess(_difficulty("tell sb to do sth", "动词+sb+to do"),
                        _difficulty("It takes sb some time to do sth", "固定句式"))
        # 非谓语 to do 增加难度
        self.assertLess(_difficulty("make up", "动词短语"), _difficulty("stop to do sth", "只接 to do"))


if __name__ == "__main__":
    unittest.main()

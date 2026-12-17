# -*- coding: utf-8 -*-
"""错题库 + 考试倒计时服务测试。"""
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from app.core.countdown import ExamCountdownService
from app.core.wrongbank import WrongBankService
from app.db import VocabDB


class TestWrongBank(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.db = VocabDB(str(Path(self.tmp.name) / "t.db"))
        self.svc = WrongBankService(self.db, upload_dir=self.tmp.name)

    def tearDown(self):
        self.db.close()
        try:
            self.tmp.cleanup()
        except OSError:
            # Windows 句柄释放延迟, 目录可能暂时删不掉(WinError 145) —— 已 ignore_cleanup_errors 兜底
            pass

    def test_add_auto_and_dedupe(self):
        a = self.svc.add_auto("Which word is correct?", {"A": "x", "B": "y"},
                              "A", "B", "解析", "语法练习")
        b = self.svc.add_auto("Which word is correct?", {"A": "x", "B": "y"},
                              "A", "C", "", "语法练习")
        self.assertEqual(a["id"], b["id"])          # 同题干去重
        self.assertEqual(self.svc.count(), 1)
        self.assertEqual(b["wrong_count"], 1)       # 同一题不累加：错误次数保持 1
        self.assertEqual(b["user_answer"], "C")     # 更新为最新错答

    def test_add_photo_and_manual(self):
        img = self.svc.save_photo(b"\xff\xd8\xfffake", ".jpg")
        self.assertTrue(img.startswith("uploads/wrongs/"))
        p = self.svc.add_photo("照片题", img, "B", "解析")
        self.assertEqual(p["source_type"], "photo")
        m = self.svc.add_manual("手动题", "C")
        self.assertEqual(m["source_type"], "manual")
        self.assertEqual(self.svc.count(), 2)

    def _make_last_correct_yesterday(self, wid):
        self.db._exec("UPDATE wrong_questions SET last_correct_date=? WHERE id=?",
                      ((date.today() - timedelta(days=1)).isoformat(), wid))
        self.db._commit()

    def test_answer_correct_twice_masters(self):
        item = self.svc.add_auto("Q?", {"A": "a", "B": "b"}, "A", "B")
        r1 = self.svc.answer(item["id"], "A")
        self.assertTrue(r1["correct"])
        self.assertFalse(r1["mastered"])            # 第一次答对未掌握
        r2 = self.svc.answer(item["id"], "A")       # 同一天重复答对，不推进
        self.assertFalse(r2["mastered"])
        self.assertEqual(r2["correct_count"], 1)
        self._make_last_correct_yesterday(item["id"])
        r3 = self.svc.answer(item["id"], "A")       # 跨天第二次答对 → 掌握
        self.assertTrue(r3["mastered"])
        self.assertEqual(r3["correct_count"], 2)

    def test_answer_wrong_resets_mastered(self):
        item = self.svc.add_auto("Q?", {"A": "a", "B": "b"}, "A", "B")
        self.svc.answer(item["id"], "A")
        self._make_last_correct_yesterday(item["id"])
        self.svc.answer(item["id"], "A")            # 已掌握
        r = self.svc.answer(item["id"], "B")        # 又答错
        self.assertFalse(r["correct"])
        self.assertFalse(r["mastered"])             # 掌握状态重置
        self.assertEqual(r["correct_count"], 0)
        self.assertEqual(r["wrong_count"], 1)        # 重练答错不累加
        misses = self.db._query("SELECT COUNT(*) FROM miss_events WHERE wrong_id=?", (item["id"],))[0][0]
        self.assertEqual(misses, 1)

    def test_context_saved_and_returned(self):
        """大题干（原文/材料）随错题入库并返回，供前端展示题目原文。"""
        ctx = "Passage: Coffee is a miracle drink. It may prevent skin cancer."
        a = self.svc.add_auto("What is coffee?", {"A": "x", "B": "y"}, "A", "B",
                              "解析", "真题阅读", context=ctx)
        self.assertEqual(a["context"], ctx)
        got = self.svc.get(a["id"])
        self.assertEqual(got["context"], ctx)
        # 重复错题更新 context
        ctx2 = "Passage: Coffee is great. New text here."
        b = self.svc.add_auto("What is coffee?", {"A": "x", "B": "y"}, "A", "B",
                              "", "真题阅读", context=ctx2)
        self.assertEqual(b["context"], ctx2)
        # 列表也带 context
        lst = self.svc.list()
        self.assertTrue(any(x["context"] == ctx2 for x in lst))

    def test_photo_batch_context(self):
        items = [
            {"question": "Q1?", "options": {"A": "a", "B": "b"}, "correct_answer": "A",
             "context": "Material: shared passage"},
            {"question": "Q2?", "options": {"A": "c", "B": "d"}, "correct_answer": "B",
             "context": "Material: shared passage"},
        ]
        saved = self.svc.add_batch(items, "uploads/wrongs/x.jpg")
        self.assertEqual(len(saved), 2)
        self.assertTrue(all(x["context"] == "Material: shared passage" for x in saved))

    def test_list_filter_and_delete(self):
        self.svc.add_auto("q1", {"A": "a", "B": "b"}, "A", "B")
        self.svc.add_photo("q2", "", "B")
        self.assertEqual(len(self.svc.list(mastered=0)), 2)
        self.assertEqual(len(self.svc.list(source_type="photo")), 1)
        self.assertTrue(self.svc.delete(1))
        self.assertEqual(self.svc.count(), 1)

    def test_answer_invalid_choice(self):
        item = self.svc.add_auto("Q?", {"A": "a", "B": "b"}, "A", "B")
        with self.assertRaises(ValueError):
            self.svc.answer(item["id"], "Z")


class TestExamCountdown(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = VocabDB(str(Path(self.tmp.name) / "t.db"))
        self.svc = ExamCountdownService(self.db)

    def tearDown(self):
        self.db.close()
        self.tmp.cleanup()

    def test_add_and_days_left(self):
        future = (date.today() + timedelta(days=30)).isoformat()
        item = self.svc.add("浙江专升本英语", future, "zhuanshengben")
        self.assertEqual(item["days_left"], 30)
        self.assertFalse(item["is_today"])
        self.assertFalse(item["passed"])

    def test_today_and_passed(self):
        today = self.svc.add("四级", date.today().isoformat(), "cet4")
        self.assertTrue(today["is_today"])
        past = self.svc.add("已考完", (date.today() - timedelta(days=5)).isoformat())
        self.assertTrue(past["passed"])
        self.assertEqual(past["days_left"], -5)

    def test_invalid_date(self):
        with self.assertRaises(ValueError):
            self.svc.add("坏日期", "2026-13-40")

    def test_list_sorted_and_delete(self):
        self.svc.add("A", (date.today() + timedelta(days=60)).isoformat())
        self.svc.add("B", (date.today() + timedelta(days=10)).isoformat())
        items = self.svc.list()
        self.assertEqual([x["name"] for x in items], ["B", "A"])  # 按日期升序
        self.assertTrue(self.svc.delete(items[0]["id"]))
        self.assertEqual(len(self.svc.list()), 1)


if __name__ == "__main__":
    unittest.main()

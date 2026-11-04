# -*- coding: utf-8 -*-
"""浙江专升本真题·翻译写作自评模式测试（2017-2023 七套卷）。"""
import tempfile
import unittest
from pathlib import Path

from app.core.practice import PracticeService


class TestZsbTranslationWriting(unittest.TestCase):
    def setUp(self):
        self.svc = PracticeService()

    def test_exams_include_zhejiang_trl(self):
        exams = self.svc.list_exams()
        trl = [e for e in exams if e["source"].endswith("翻译写作")]
        self.assertGreaterEqual(len(trl), 7)
        for e in trl:
            types = {s["type"] for s in e["sections"]}
            self.assertIn("translation", types)
            self.assertIn("writing", types)
            for s in e["sections"]:
                self.assertGreaterEqual(s["question_count"], 1)

    def test_translation_selfcheck_flow(self):
        sess = self.svc.start_exam("2023_浙江_翻译写作", "translation")
        self.assertEqual(sess["format"], "selfcheck")
        self.assertEqual(sess["total"], 10)
        for q in sess["questions"]:
            self.assertIn("answer", q)      # 自评题带参考答案
            self.assertIn("type", q)
        q0 = sess["questions"][0]
        # 用 rating=1 自评“记住了”
        res = self.svc.answer_exam(sess["session_id"], q0["no"], rating=1)
        self.assertTrue(res["correct"])
        self.assertEqual(res["your_answer"], "记住了")
        # rating=0 自评“没记住”
        q1 = sess["questions"][1]
        res2 = self.svc.answer_exam(sess["session_id"], q1["no"], rating=0)
        self.assertFalse(res2["correct"])

    def test_writing_selfcheck(self):
        sess = self.svc.start_exam("2023_浙江_翻译写作", "writing")
        self.assertEqual(sess["format"], "selfcheck")
        self.assertEqual(sess["total"], 1)
        q = sess["questions"][0]
        self.assertEqual(q["type"], "writing")
        self.assertTrue(q["answer"])       # 有范文
        res = self.svc.answer_exam(sess["session_id"], q["no"], rating=1)
        self.assertTrue(res["correct"])

    def test_mcq_exam_still_works(self):
        # 老的选择题卷仍走 choice 模式
        exams = self.svc.list_exams()
        src = next(e["source"] for e in exams if any(s["type"] == "reading" for s in e["sections"]))
        sess = self.svc.start_exam(src, "reading")
        self.assertEqual(sess["format"], "choice")
        self.assertGreater(sess["total"], 0)

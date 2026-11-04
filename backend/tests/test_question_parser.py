# -*- coding: utf-8 -*-
"""作业帮式拍题解析测试：题干/选项结构化 + 题库匹配。"""
import unittest

from app.core import question_parser


class TestQuestionParser(unittest.TestCase):
    def test_split_options(self):
        r = question_parser.parse_question(
            "21. The teacher is strict ______ his students. A. with B. in C. to D. at")
        self.assertEqual(r["question"], "The teacher is strict ______ his students.")
        self.assertEqual(r["options"], {"A": "with", "B": "in", "C": "to", "D": "at"})

    def test_no_options(self):
        r = question_parser.parse_question("Translate this sentence into English.")
        self.assertEqual(r["options"], {})

    def test_split_extracts_shared_context(self):
        """整面阅读/完形：首题前的原文提取为 context，题干不再吞材料。"""
        text = ("Passage: The sun is a star at the center of our solar system. "
                "It is a nearly perfect sphere of hot plasma, heated to incandescence "
                "by nuclear fusion reactions in its core.\n\n"
                "1. What is the sun?\nA. A planet B. A star C. A moon D. A comet\n\n"
                "2. How does the sun radiate energy?\nA. As sound B. As light C. As wind D. As water")
        r = question_parser.split_questions(text)
        self.assertEqual(len(r), 2)
        self.assertEqual(r[0]["question"], "What is the sun?")
        self.assertIn("The sun is a star", r[0].get("context", ""))
        self.assertEqual(r[1]["context"], r[0]["context"])

    def test_match_bank(self):
        m = question_parser.match_bank("The teacher is strict ______ his students.")
        self.assertIsNotNone(m)
        self.assertEqual(m["answer"], "A")
        self.assertEqual(m["category"], "词法·介连")
        self.assertIn("strict with", m["explanation"])

    def test_no_match_returns_none(self):
        self.assertIsNone(question_parser.match_bank("Which color do you like most?"))
    def test_answer_bubble_not_confused_with_options(self):
        r = question_parser.parse_question(
            "(C)1. My father wants to achieve success after he retires.\n"
            "A. Which B. That C. What D. Those")
        self.assertEqual(r["question"], "My father wants to achieve success after he retires.")
        self.assertEqual(r["options"]["A"], "Which")
        self.assertEqual(r["options"]["D"], "Those")
        self.assertIn("C", r["marked_answers"])

    def test_split_questions_multi_page(self):
        text = ("\u25cf\u5960\u5b9e\u57fa\u7840\n"
                "(C)1. Q one here.\nA. a B. b C. c D. d\n"
                "(B)2. Q two here.\nA. e B. f C. g D. h\n")
        qs = question_parser.split_questions(text)
        self.assertEqual(len(qs), 2)
        self.assertEqual(qs[0]["question"], "Q one here.")
        self.assertEqual(qs[0]["marked_answers"], ["C"])
        self.assertEqual(qs[1]["question"], "Q two here.")
        self.assertEqual(qs[1]["marked_answers"], ["B"])

    def test_split_questions_geo_bbox(self):
        lines = [
            {"text": "(C)1. Q one here.", "x1": 10, "y1": 10, "x2": 200, "y2": 40},
            {"text": "A. a", "x1": 10, "y1": 50, "x2": 50, "y2": 70},
            {"text": "B. b", "x1": 60, "y1": 50, "x2": 100, "y2": 70},
            {"text": "C. c", "x1": 110, "y1": 50, "x2": 150, "y2": 70},
            {"text": "D. d", "x1": 160, "y1": 50, "x2": 200, "y2": 70},
        ]
        qs = question_parser.split_questions_geo(lines)
        self.assertEqual(len(qs), 1)
        b = qs[0]["bbox"]
        self.assertEqual(b["x1"], 10)
        self.assertEqual(b["y1"], 10)
        self.assertEqual(b["x2"], 200)
        self.assertEqual(b["y2"], 70)

    def test_split_questions_plain_text_no_bbox(self):
        qs = question_parser.split_questions("(C)1. Q one here.\nA. a B. b C. c D. d")
        self.assertEqual(len(qs), 1)
        self.assertNotIn("bbox", qs[0])

    def test_strip_noise_from_options(self):
        r = question_parser.parse_question(
            "Q here. A. one B. two 60 C. three D. four cle")
        self.assertEqual(r["options"]["B"], "two")
        self.assertEqual(r["options"]["D"], "four")

    def test_classify_qtype_single(self):
        self.assertEqual(
            question_parser.classify_qtype(
                "The teacher is strict ______ his students.",
                {"A": "with", "B": "in", "C": "to", "D": "at"}), "单选题")

    def test_classify_qtype_translation(self):
        self.assertEqual(question_parser.classify_qtype(
            "Translate the following sentence into English."), "翻译题")
        self.assertEqual(question_parser.classify_qtype(
            "将下列句子翻译成中文。"), "翻译题")

    def test_classify_qtype_writing(self):
        self.assertEqual(question_parser.classify_qtype(
            "Write a composition about your holiday."), "写作题")

    def test_classify_qtype_cloze_with_context(self):
        ctx = ("Once upon a time there was a little girl. She lived in a village "
               "near the forest. Every day she went to visit her grandmother.")
        self.assertEqual(question_parser.classify_qtype(
            "第 21 空", {"A": "a", "B": "b", "C": "c", "D": "d"}, ctx), "完形填空")

    def test_classify_qtype_reading_with_context(self):
        ctx = ("The sun is a star at the center of our solar system. It is a nearly "
               "perfect sphere of hot plasma heated by fusion reactions.")
        self.assertEqual(question_parser.classify_qtype(
            "What is the sun?", {"A": "A planet", "B": "A star", "C": "A moon", "D": "A comet"}, ctx),
            "阅读理解")

    def test_classify_qtype_blank(self):
        self.assertEqual(question_parser.classify_qtype(
            "I have a ____ cat."), "填空题")

    def test_context_keeps_paragraphs(self):
        """大题干保留段落换行，不再一块。"""
        text = ("The sun is a star at the center of our solar system. It is a nearly perfect "
                "sphere of hot plasma, heated by nuclear fusion in its core.\n"
                "Every planet in our system orbits the sun in a predictable path. "
                "Gravity keeps them in place.\n\n"
                "1. What is the sun?\nA. A planet B. A star C. A moon D. A comet")
        r = question_parser.split_questions(text)
        self.assertEqual(len(r), 1)
        ctx = r[0].get("context", "")
        self.assertGreaterEqual(ctx.count("\n"), 1)
        # 第一段与第二段分开
        self.assertIn("fusion in its core.\nEvery planet", ctx)
        self.assertNotIn("core. Every planet", ctx)

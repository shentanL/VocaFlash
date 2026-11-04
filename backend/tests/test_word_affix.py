# -*- coding: utf-8 -*-
"""词根词缀分析器测试（借鉴「不背单词」词根模块）。"""
import unittest

from app.core.word_affix import analyze, related_words


class TestWordAffix(unittest.TestCase):
    def test_prefix_suffix_split(self):
        a = analyze("unhappy")
        self.assertEqual(a["prefix"], "un")
        self.assertEqual(a["root"], "happy")
        a2 = analyze("happiness")
        self.assertEqual(a2["suffix"], "ness")
        self.assertEqual(a2["root"], "happy")
        a3 = analyze("national")
        self.assertEqual(a3["root"], "nation")
        self.assertEqual(a3["suffix"], "al")

    def test_no_false_positive(self):
        self.assertIsNone(analyze("sixteen"))
        self.assertIsNone(analyze("judge"))
        self.assertIsNone(analyze("shelf"))

    def test_related_words(self):
        rel = related_words("happy")
        self.assertIsInstance(rel, list)
        # 派生词应来自词库且与 happy 相关
        self.assertTrue(all(w in ("happiness", "unhappy", "happily") for w in rel))

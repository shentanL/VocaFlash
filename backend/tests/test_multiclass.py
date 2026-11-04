# -*- coding: utf-8 -*-
"""一词多词性(兼类词)标注测试。"""
import json
import unittest
from pathlib import Path

from app.core.multiclass import multiclass


class TestMulticlass(unittest.TestCase):
    def test_known_words(self):
        self.assertEqual(multiclass("answer"), "nv")     # 名·动
        self.assertEqual(multiclass("study"), "nv")
        self.assertEqual(multiclass("water"), "nv")
        self.assertEqual(multiclass("enough"), "multi")  # 多词性
        self.assertEqual(multiclass("fast"), "multi")
        self.assertEqual(multiclass("hard"), "triple")   # 三词性
        self.assertEqual(multiclass("cold"), "triple")

    def test_unknown_word_empty(self):
        self.assertEqual(multiclass("zzzzz"), "")

    def test_data_coverage(self):
        p = Path(__file__).parent.parent / "app" / "data" / "word_multiclass.json"
        data = json.loads(p.read_text(encoding="utf-8")).get("multiclass", {})
        self.assertGreater(len(data), 2000)
        self.assertIn("answer", data)


if __name__ == "__main__":
    unittest.main()

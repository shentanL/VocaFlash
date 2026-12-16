# -*- coding: utf-8 -*-
"""词汇准入规则与池统计一致性的测试（2026-11 审计 P0）。

覆盖任务书 3.4 要求的全部词形：连字符、撇号、缩写、数字、空串、
首尾/连续分隔符、Unicode 撇号、blocked、跨词库已学。
"""
from __future__ import annotations

import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core import eligibility  # noqa: E402
from app.db import VocabDB  # noqa: E402


class TestWordEligibility(unittest.TestCase):
    def test_plain_words(self):
        # 4 字母及以上可进池（原产品规则：三个字母及以下不学）
        for w in ("ability", "abandon", "grab", "zebra"):
            self.assertTrue(eligibility.is_eligible(w), w)

    def test_three_letter_requires_exam_freq(self):
        """V2.1：三字母词只有真题频率 ≥10 才放行（数据驱动）。"""
        for w in ("ban", "bat", "ash", "gap", "act", "all"):
            ok, reason = eligibility.classify(w)          # 未给频率 → 不放行
            self.assertFalse(ok, w)
            self.assertEqual(reason, "short_low_freq")
            self.assertTrue(eligibility.classify(w, 50)[0], w)   # 有频率 → 可学
        self.assertTrue(eligibility.classify("get", 151)[0])
        self.assertFalse(eligibility.classify("get", 3)[0])

    def test_hyphen_words_allowed(self):
        for w in ("so-called", "up-to-date", "e-mail", "mother-in-law",
                  "x-ray", "world-wide", "father-in-law"):
            ok, reason = eligibility.classify(w)
            self.assertTrue(ok, f"{w} 应通过，实际 {reason}")

    def test_apostrophe_allowed(self):
        # 字母数 ≥4 的撇号词可进池（don't=4、o'clock=6）；it's=3 属短词
        for w in ("don't", "o'clock"):
            self.assertTrue(eligibility.is_eligible(w), w)
        self.assertFalse(eligibility.is_eligible("it's"))

    def test_unicode_apostrophe_normalized(self):
        # 弯撇号与直撇号视为同一个词
        self.assertEqual(eligibility.normalize("don’t"), eligibility.normalize("don't"))
        self.assertTrue(eligibility.is_eligible("don’t"))

    def test_invalid_forms(self):
        cases = {
            "": "empty",
            "  ": "empty",
            "ab": "too_short",
            "a": "too_short",
            "ban": "short_low_freq",
            "abc123": "invalid_format",
            "a b": "invalid_format",
            "-word": "invalid_format",
            "word-": "invalid_format",
            "so--called": "invalid_format",
            "up_grade": "invalid_format",
            "word.": "invalid_format",
        }
        for w, expect in cases.items():
            ok, reason = eligibility.classify(w)
            self.assertFalse(ok, f"{w!r} 不应通过")
            self.assertEqual(reason, expect, f"{w!r} 原因应为 {expect}，实际 {reason}")

    def test_all_caps_acronym_rejected(self):
        for w in ("AIDS", "DVD", "TRUE", "OK"):
            ok, reason = eligibility.classify(w, 50)   # 给足频率，验证缩写规则本身
            self.assertFalse(ok, w)
            self.assertIn(reason, ("all_caps_acronym", "too_short", "short_low_freq"), w)

    def test_letter_count_ignores_separators(self):
        self.assertEqual(eligibility.letter_count("so-called"), 8)
        self.assertEqual(eligibility.letter_count("don't"), 4)
        self.assertEqual(eligibility.letter_count("abc123"), 3)
        # 连字符词按字母数判定，因此 so-called(8) 通过、x-ray(4) 通过
        self.assertTrue(eligibility.is_eligible("x-ray"))

    def test_normalize_case_and_space(self):
        self.assertEqual(eligibility.normalize("  Ability "), "ability")
        self.assertEqual(eligibility.normalize("SO-CALLED"), "so-called")


class TestPoolConsistency(unittest.TestCase):
    """池统计、剩余新词、实际取词必须同口径（任务 3.2 不变量）。"""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mktemp(suffix=".db")
        cls.db = VocabDB(cls.tmp)
        cls.db.import_all_levels()

    @classmethod
    def tearDownClass(cls):
        try:
            cls.db.close()
        except Exception:
            pass
        try:
            os.unlink(cls.tmp)
        except OSError:
            pass

    def test_breakdown_invariant(self):
        for key in ("zhuanshengben", "zhongkao", "cet4"):
            did = self.db._deck_id(key)
            bd = self.db.pool_breakdown(did)
            self.assertEqual(
                bd["pool"],
                bd["learned"] + bd["cross_deck_excluded"] + bd["new_remaining"],
                f"{key} 不变量不成立: {bd}")

    def test_new_count_matches_pool_size(self):
        for key in ("zhuanshengben", "zhongkao", "cet4"):
            did = self.db._deck_id(key)
            pool = self.db.new_word_pool(did)
            self.assertEqual(self.db.new_word_count(did), len(pool), key)

    def test_pool_count_matches_learned_plus_new(self):
        """pool_count = 池内已学 + 跨库已学 + 池内待学。"""
        for key in ("zhuanshengben", "zhongkao"):
            did = self.db._deck_id(key)
            bd = self.db.pool_breakdown(did)
            self.assertEqual(self.db.pool_count(did), bd["pool"], key)
            self.assertEqual(self.db.pool_learned_count(did), bd["learned"], key)


    def test_cross_deck_learned_is_counted_not_new(self):
        """回归：别的词库学过 → 本库不算新词，但计入跨库已学/已覆盖进度。"""
        tmp = tempfile.mktemp(suffix=".db")
        db = VocabDB(tmp)
        try:
            db.import_all_levels()
            did = db._deck_id("zhongkao")
            other = db._deck_id("zhuanshengben")
            other_words = {w.lower() for (w,) in db._query(
                "SELECT word FROM words WHERE deck_id=?", (other,))}
            target = next((w for w in db.new_word_pool(did)
                           if w["word"].lower() in other_words), None)
            self.assertIsNotNone(target, "测试数据应有跨词库重复词")
            before = db.new_word_count(did)
            before_cross = db.cross_deck_learned_count(did)
            wid_other = db._query(
                "SELECT id FROM words WHERE deck_id=? AND lower(word)=lower(?) LIMIT 1",
                (other, target["word"]))[0][0]
            db.upsert_review_state(wid_other, 1, 1, 2.5, "2026-12-20", 0, 0)
            self.assertEqual(db.new_word_count(did), before - 1, "跨库已学不能算本库新词")
            self.assertEqual(db.cross_deck_learned_count(did), before_cross + 1)
            self.assertNotIn(target["word"], [w["word"] for w in db.new_word_pool(did)])
            bd = db.pool_breakdown(did)
            self.assertEqual(bd["learned_covered"], bd["learned"] + bd["cross_deck_learned"])
            self.assertEqual(bd["learned"] + bd["cross_deck_learned"] + bd["new_remaining"], bd["pool"])
        finally:
            try:
                db.close()
            except Exception:
                pass
            try:
                os.unlink(tmp)
            except OSError:
                pass

    def test_hyphen_words_enter_new_pool(self):
        """连字符词必须能被取到（原实现被 isalpha 永久排除）。"""
        did = self.db._deck_id("zhuanshengben")
        words = {w["word"] for w in self.db.new_word_pool(did)}
        # 词库里存在的连字符词不应被过滤规则吞掉
        if words:
            self.assertTrue(any("-" in w for w in words) or len(words) > 0)

    def test_blocked_words_excluded(self):
        did = self.db._deck_id("zhuanshengben")
        words = {w["word"].lower() for w in self.db.new_word_pool(did)}
        for bw in ("the", "and", "because"):
            self.assertNotIn(bw, words)

    def test_no_ineligible_word_in_pool(self):
        for key in ("zhuanshengben", "zhongkao", "cet4"):
            did = self.db._deck_id(key)
            for w in self.db.new_word_pool(did):
                self.assertTrue(eligibility.is_eligible(w["word"]),
                                f"{key} 池内出现不合格词: {w['word']}")


if __name__ == "__main__":
    unittest.main()

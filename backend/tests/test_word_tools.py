# -*- coding: utf-8 -*-
"""\u9898\u76ee\u751f\u8bcd + \u80cc\u5355\u8bcd\u65b0\u673a\u5236\u6d4b\u8bd5\uff1a\u67e5\u8bcd/\u6536\u85cf/\u751f\u8bcd\u672c/\u8003\u9891/\u8fde\u9519\u91cd\u5b66/\u9000\u51fa\u7eed\u5b66\u3002"""
import tempfile
import unittest
from datetime import date
from pathlib import Path

from app.db import VocabDB
from app.core import word_tools
from app.core.study import StudyService
from app.core.scheduler import SessionType


def make_db():
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp.close()
    db = VocabDB(tmp.name)
    db.import_all_levels()
    return db, tmp.name


class TestWordTools(unittest.TestCase):
    def setUp(self):
        self.db, self.path = make_db()
        self.addCleanup(self._cleanup)

    def _cleanup(self):
        try:
            self.db.close()
            Path(self.path).unlink()
        except OSError:
            pass

    def test_lookup_library_word(self):
        info = self.db.word_lookup("apple")
        self.assertIsNotNone(info)
        self.assertTrue(info["in_library"])
        self.assertTrue(info["meaning"])

    def test_collect_library_word_enters_review(self):
        r = self.db.collect_word("apple", "\u6211\u6709\u4e00\u4e2a\u82f9\u679c\u3002", "\u771f\u9898")
        self.assertTrue(r["in_library"])
        self.assertTrue(r["collected"])
        info = self.db.word_lookup("apple")
        # P0 搜索入队：词库内收藏进入 learning_pins 学习队列（pending），
        # 不再直接写 review_state（FSRS 记录由实际作答产生）。
        pins = [p for p in self.db.list_pins() if p["pin_id"] == r.get("pin_id")]
        self.assertTrue(pins, "收藏词库词后应出现在学习队列 learning_pins")
        self.assertEqual(pins[0]["word"].lower(), "apple")
        self.assertEqual(pins[0]["state"], "pending")
        # \u91cd\u590d\u6536\u85cf\u4e0d\u91cd\u590d\u52a0
        r2 = self.db.collect_word("apple")
        self.assertFalse(r2["collected"])

    def test_collect_outside_library_enters_notes(self):
        r = self.db.collect_word("zzzzquux", "This is a zzzzquux word.", "\u5957\u5377A")
        self.assertFalse(r["in_library"])
        self.assertTrue(r["collected"])
        info = self.db.word_lookup("zzzzquux")
        self.assertIsNotNone(info)
        self.assertFalse(info["in_library"])
        self.assertEqual(info["context_sentence"], "This is a zzzzquux word.")
        notes = self.db.note_words()
        self.assertTrue(any(n["word"] == "zzzzquux" for n in notes))

    def test_extract_unknown_filters_learned_and_noted(self):
        self.db.collect_word("apple")  # \u6536\u85cf\u540e\u5e94\u4ece\u6e05\u5355\u6d88\u5931
        self.db.collect_word("zzzzquux")
        words = word_tools.extract_unknown(self.db, [
            "I have an apple and a zzzzquux banana today.",
            "The teacher is strict with his students.",  # \u4e2d\u65e5\u5e38\u8bcd
        ], limit=10)
        found = {w["word"] for w in words}
        self.assertNotIn("apple", found)
        self.assertNotIn("zzzzquux", found)
        self.assertTrue(found)  # \u8fd8\u6709\u5176\u4ed6\u751f\u8bcd\u88ab\u63d0\u53d6

    def test_exam_freq_written(self):
        fm = word_tools.exam_freq_map()
        self.assertGreater(len(fm), 100)
        self.db.set_exam_freqs(fm)
        top = self.db.words_with_exam_freq(
            self.db._deck_id("zhuanshengben"), limit=5)
        self.assertGreaterEqual(len(top), 1)


class TestStudyRetryAndResume(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        tmp.close()
        self.db = VocabDB(tmp.name)
        self.db.import_all_levels()
        self.svc = StudyService(self.db, today_fn=lambda: date(2026, 8, 12))
        self.path = tmp.name
        self.addCleanup(self._cleanup)

    def _cleanup(self):
        try:
            self.db.close()
            Path(self.path).unlink()
        except OSError:
            pass

    def test_wrong_card_requeued_once(self):
        s = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        first = s["cards"][0]
        r = self.svc.answer(s["session_id"], first["word_id"], 0)  # \u7b2c\u4e00\u6b21\u9519
        self.assertFalse(r["correct"])
        self.assertFalse(r["session_done"])
        # \u8fde\u9519\u91cd\u5b66\uff1a\u540c\u4e00\u8bcd\u6392\u5230\u961f\u5c3e
        self.assertTrue(self.db.card_in_retry(s["session_id"], first["word_id"]))
        # \u91cd\u5b66\u518d\u7b54\u4e00\u6b21\uff08\u5141\u8bb8\u91cd\u7b54\uff09
        r2 = self.svc.answer(s["session_id"], first["word_id"], 5)
        self.assertTrue(r2["correct"])
        self.assertFalse(self.db.card_in_retry(s["session_id"], first["word_id"]))

    def test_resume_and_pending(self):
        s = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        first = s["cards"][0]
        self.svc.answer(s["session_id"], first["word_id"], 5)
        info = self.svc.pending_session("zhuanshengben")
        self.assertIsNotNone(info)
        self.assertEqual(info["session_id"], s["session_id"])
        self.assertGreater(info["remaining"], 0)
        resumed = self.svc.resume_session(s["session_id"])
        self.assertTrue(resumed["resumed"])
        self.assertEqual(resumed["card_count"], info["remaining"])
        # \u7eed\u5b66\u540e\u7b54\u5b8c\u5269\u4f59\u5361\u5c31\u7ed3\u675f
        for c in resumed["cards"]:
            self.svc.answer(resumed["session_id"], c["word_id"], 5)
        self.assertEqual(self.svc.pending_session("zhuanshengben"), None)

class TestLemmatizeLookup(unittest.TestCase):
    """\u8bcd\u5f62\u8fd8\u539f\uff1a\u9898\u76ee\u4e2d\u53d8\u5f62\u8bcd\u80fd\u8fd8\u539f\u5230\u8bcd\u5e93\u539f\u5f62\u3002"""

    def setUp(self):
        self.db, self.path = make_db()
        self.addCleanup(self._cleanup)

    def _cleanup(self):
        try:
            self.db.close()
            Path(self.path).unlink()
        except OSError:
            pass

    def test_common_inflections(self):
        # \u8bcd\u5e93\u65e0\u53d8\u5f62\u8bcd\u6761\uff0c\u5fc5\u987b\u8fd8\u539f\u5230\u539f\u5f62
        cases = [
            ("studied", "study"), ("children", "child"), ("went", "go"),
            ("stopped", "stop"), ("happier", "happy"), ("happiest", "happy"),
            ("knives", "knife"), ("men", "man"), ("feet", "foot"), ("had", "have"),
            ("cried", "cry"), ("geese", "goose"), ("eaten", "eat"),
            ("admitted", "admit"), ("bigger", "big"), ("wolves", "wolf"),
            ("making", "make"), ("writes", "write"), ("mice", "mouse"),
            ("playing", "play"), ("tried", "try"), ("carried", "carry"),
        ]
        for w, base in cases:
            info = self.db.word_lookup(w)
            self.assertIsNotNone(info, f"{w} \u672a\u547d\u4e2d")
            self.assertTrue(info["in_library"], f"{w} \u672a\u8ba4\u4e3a\u8bcd\u5e93\u8bcd")
            self.assertEqual(info["word"].lower(), base, f"{w} \u5e94\u8fd8\u539f\u4e3a {base}")

    def test_word_itself_in_library(self):
        # \u8bcd\u5e93\u672c\u8eab\u6709\u8be5\u8bcd\u6761\u65f6\uff0c\u7cbe\u786e\u547d\u4e2d\u8fd4\u56de\u81ea\u8eab\uff08running/better/more \u7b49\uff09
        for w in ("running", "better", "more", "worst"):
            info = self.db.word_lookup(w)
            self.assertTrue(info and info["in_library"], w)
            self.assertEqual(info["word"].lower(), w)

    def test_extract_returns_lemma(self):
        """\u751f\u8bcd\u6e05\u5355\u63a8\u8350\u539f\u5f62\uff0c\u6536\u85cf\u5f52\u5e76\u5230\u8bcd\u5e93\u539f\u5f62\u3002"""
        words = word_tools.extract_unknown(self.db, [
            "He stopped playing and studied harder yesterday."
        ], limit=20)
        by_word = {w["word"]: w for w in words}
        self.assertIn("stop", by_word)
        self.assertIn("play", by_word)
        self.assertIn("study", by_word)
        for w in words:
            if w["in_library"]:
                self.assertEqual(w["word"].lower(), self.db.word_lookup(w["word"])["word"].lower())

class TestCollectOnWrong(unittest.TestCase):
    """\u7b54\u9519\u81ea\u52a8\u6536\u751f\u8bcd\uff1a\u53ea\u8fdb\u751f\u8bcd\u672c\uff08notebook-only\uff09\uff0c\u4e0d\u5360\u5b66\u4e60\u961f\u5217\u3001\u4e0d\u5199 review_state\uff08F9\uff09\u3002"""

    def setUp(self):
        self.db, self.path = make_db()
        self.addCleanup(self._cleanup)

    def _cleanup(self):
        try:
            self.db.close()
            Path(self.path).unlink()
        except OSError:
            pass

    def test_collect_question_words(self):
        r = word_tools.collect_question_words(
            self.db,
            question="The teacher is strict with his students.",
            options={"A": "strict", "B": "lazy", "C": "kind", "D": "curious"},
            source="\u6d4b\u8bd5")
        self.assertGreater(r["collected"], 0)
        # F9：答错自动收录只进生词本（notebook-only），不占学习队列、不写 review_state
        for w in ("strict", "lazy", "curious"):
            info = self.db.word_lookup(w)
            if info and info["in_library"]:
                self.assertIsNone(self.db.get_review_state(info["word_id"]), w)
                nb = self.db._query(
                    "SELECT COUNT(*) FROM learning_pins WHERE word_key=? AND collected=1"
                    " AND state='released' AND source='notebook'", (w.lower(),))[0][0]
                self.assertGreaterEqual(nb, 1, w)
        # \u91cd\u590d\u8c03\u7528\u4e0d\u91cd\u590d\u6536\uff1a\u7b2c\u4e8c\u6b21 collected=0
        r2 = word_tools.collect_question_words(
            self.db, question="The teacher is strict with his students.",
            options={"A": "strict", "B": "lazy", "C": "kind", "D": "curious"},
            source="\u6d4b\u8bd5")
        self.assertEqual(r2["collected"], 0)

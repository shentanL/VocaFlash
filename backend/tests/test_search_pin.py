# -*- coding: utf-8 -*-
"""搜索加入标准学习队列（learning_pins）测试。"""
import tempfile
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path

from app.db import VocabDB
from app.core.study import StudyService
from app.core.scheduler import SessionType
from app.core import eligibility


def make_service(seed_date: date = date(2026, 8, 12)) -> StudyService:
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp.close()
    db = VocabDB(tmp.name)
    db.import_all_levels()
    svc = StudyService(db, today_fn=lambda: seed_date)
    svc._tmp_path = tmp.name
    return svc


def find_words(db, deck_key, n, learned=False, due="2099-01-01"):
    did = db._deck_id(deck_key)
    cond = db._learn_cond(did, "w")
    lim = max(int(n) * 40, 200)
    if learned:
        sql = ("SELECT w.id, w.word FROM words w JOIN review_state r ON r.word_id=w.id"
               " WHERE w.deck_id=? AND r.due_date=? AND r.mastered=0 AND r.reps>0"
               + cond + " LIMIT ?")
        rows = db._query(sql, (did, due, lim))
    else:
        sql = ("SELECT w.id, w.word FROM words w WHERE w.deck_id=? AND NOT EXISTS"
               " (SELECT 1 FROM review_state r WHERE r.word_id=w.id)" + cond + " LIMIT ?")
        rows = db._query(sql, (did, lim))
    return [(int(r[0]), r[1]) for r in rows if eligibility.is_eligible(r[1])][:n]


class TestSearchPin(unittest.TestCase):
    def setUp(self):
        self.svc = make_service()
        self.db = self.svc.db
        self.addCleanup(self._cleanup)

    def _cleanup(self):
        try:
            self.svc.db.close()
            Path(self.svc._tmp_path).unlink()
        except OSError:
            pass

    def test_pin_unlearned_appears_once_formal_first_learn_and_weekly_eligible(self):
        wid, word = find_words(self.db, "zhuanshengben", 1, learned=False)[0]
        res = self.db.pin_word(word_id=wid, word=word, source="search")
        self.assertEqual(res["status"], "created")
        self.assertEqual(res["word_state"], "new")
        # 幂等
        res2 = self.db.pin_word(word_id=wid, word=word, source="search")
        self.assertEqual(res2["status"], "exists")
        self.assertIsNone(self.db.get_review_state(wid))  # 未学不建空复习记录
        s = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        pins = [c for c in s["cards"] if c["word_id"] == wid]
        self.assertEqual(len(pins), 1)
        self.assertTrue(pins[0]["is_new"])
        self.assertTrue(self.db.card_is_pin(s["session_id"], wid))
        r = self.svc.answer(s["session_id"], wid, 4, 0)
        self.assertTrue(r["correct"])
        rs = self.db.get_review_state(wid)
        self.assertIsNotNone(rs)
        self.assertEqual(int(rs["reps"]), 1)
        ev = self.db._query(
            "SELECT is_formal, event_type FROM session_answers WHERE session_id=? AND word_id=?",
            (s["session_id"], wid))[-1]
        self.assertEqual(int(ev[0]), 1)
        self.assertEqual(ev[1], "first_learn")
        # 周测词池：搜索 pin 的正式首学自动进入本周 eligible_words
        from datetime import date as _date, timedelta as _td
        from app.core.weekly import WeeklyAssessmentService
        _started = self.db._query(
            "SELECT started_at FROM study_sessions WHERE id=?", (s["session_id"],))[0][0][:10]
        _d = _date.fromisoformat(_started)
        _ws = (_d - _td(days=_d.weekday())).isoformat()
        _we = (_d + _td(days=6 - _d.weekday())).isoformat()
        wa = WeeklyAssessmentService(
            self.db, now_fn=lambda: datetime.fromisoformat(_started + "T12:00:00"))
        els = wa.eligible_words(_ws, _we)
        self.assertIn(wid, [e["word_id"] for e in els])
        pin = [p for p in self.db.list_pins() if p["word_id"] == wid][0]
        self.assertEqual(pin["state"], "active")
        # 已按 FSRS 排到未来，下一轮标准学习不会再次强行出现
        s2 = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        self.assertNotIn(wid, [c["word_id"] for c in s2["cards"]])

    def test_pin_learned_not_due_is_formal_review_and_reschedules(self):
        wid, word = find_words(self.db, "zhuanshengben", 1, learned=False)[0]
        today = "2026-08-12"
        self.db.upsert_review_state(wid, 3, 5, 2.5, "2099-01-01", 0, 0, 0,
                                    stability=5.0, difficulty=5.0, fsrs_state=2,
                                    last_review="2026-08-01", reps=3)
        before = self.db.get_review_state(wid)
        self.db.pin_word(word_id=wid, word=word, source="search")
        s = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        self.assertEqual(len([c for c in s["cards"] if c["word_id"] == wid]), 1)
        self.svc.answer(s["session_id"], wid, 5, 0)
        after = self.db.get_review_state(wid)
        self.assertGreater(int(after["reps"]), int(before["reps"]))
        self.assertEqual(str(after["last_review"])[:10], today)
        ev = self.db._query(
            "SELECT is_formal, event_type FROM session_answers WHERE session_id=? AND word_id=?"
            " ORDER BY id DESC LIMIT 1", (s["session_id"], wid))[0]
        self.assertEqual(int(ev[0]), 1)
        self.assertEqual(ev[1], "formal_review")

    def test_pin_cap_three_and_pending_fifo(self):
        words = find_words(self.db, "zhuanshengben", 4, learned=False)
        wids = [w[0] for w in words[:4]]
        for wid, word in words[:4]:
            self.assertEqual(self.db.pin_word(word_id=wid, word=word)["status"], "created")
        s1 = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        got = [c["word_id"] for c in s1["cards"] if self.db.card_is_pin(s1["session_id"], c["word_id"])]
        self.assertEqual(len(got), 3)
        self.assertEqual(set(got), set(wids[:3]))
        for wid in got:
            self.svc.answer(s1["session_id"], wid, 5, 0)
        s2 = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        got2 = [c["word_id"] for c in s2["cards"] if self.db.card_is_pin(s2["session_id"], c["word_id"])]
        self.assertEqual(got2, [wids[3]])

    def test_collect_word_no_longer_creates_limbo_and_shows_in_collected(self):
        wid, word = find_words(self.db, "zhuanshengben", 1, learned=False)[0]
        r = self.db.collect_word(word, source="测试")
        self.assertTrue(r.get("collected"))
        self.assertIsNone(self.db.get_review_state(wid))
        rows, _ = self.db.collected_words(limit=200, offset=0, q=word)
        self.assertTrue(any((x.get("word") or "").lower() == word.lower() for x in rows))
        self.assertTrue(self.db.unpin_word(word))
        rows2, _ = self.db.collected_words(limit=200, offset=0, q=word)
        self.assertFalse(any((x.get("word") or "").lower() == word.lower() for x in rows2))
        # 清理残留的已过时 limbo（不产生新空 review_state）
        self.assertIsNone(self.db.get_review_state(wid))

    def test_pinned_word_is_extra_in_merged_round_two_without_changing_quota(self):
        # 全池学完 → 二轮合并；所有到期日推远，只留一张搜索 pin
        for deck in ("zhongkao", "zhuanshengben"):
            did = int(self.db._deck_id(deck))
            rows = self.db._query(
                "SELECT w.id FROM words w WHERE w.deck_id=?" + self.db._learn_cond(did, "w"),
                (did,))
            for (wid,) in rows:
                self.db.upsert_review_state(
                    wid, 3, 5, 2.5, "2099-01-01", 0, 0, 0, stability=5.0,
                    difficulty=5.0, fsrs_state=2, last_review="2026-08-01",
                    reps=3, commit=False)
            self.db._commit()
        did = int(self.db._deck_id("zhuanshengben"))
        rows = self.db._query(
            "SELECT w.id, w.word FROM words w WHERE w.deck_id=?"
            + self.db._learn_cond(did, "w") + " LIMIT 200", (did,))
        wid, word = next((int(a), b) for a, b in rows if eligibility.is_eligible(b))
        self.assertEqual(self.db.pin_word(word_id=wid, word=word)["status"], "created")
        s = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        self.assertEqual(s["plan"]["round"], 2)
        self.assertEqual(s["plan"]["pinned_words"], 1)
        self.assertEqual(s["plan"]["review_words"], 0)
        self.assertEqual(s["plan"]["total_cards"], 1)
        self.assertIn(wid, [c["word_id"] for c in s["cards"]])
        reason = self.db.card_reason(s["session_id"], wid)
        self.assertIn("SEARCH_PIN", reason)
        before = self.db.get_review_state(wid)
        self.svc.answer(s["session_id"], wid, 5, 0)
        after = self.db.get_review_state(wid)
        self.assertGreater(int(after["reps"]), int(before["reps"]))

    def test_pinned_non_core_word_enters_due_pool(self):
        did = int(self.db._deck_id("zhuanshengben"))
        cond = (self.db._learn_cond(did, "w") or "").strip()
        core = cond[3:].strip() if cond.upper().startswith("AND") else cond
        rows = self.db._query(
            "SELECT w.id, w.word FROM words w WHERE w.deck_id=? AND NOT (" + core + ")"
            " AND NOT EXISTS (SELECT 1 FROM review_state r WHERE r.word_id=w.id) LIMIT 200",
            (did,))
        pick = None
        for wid, word in rows:
            if eligibility.is_eligible(word):
                pick = (int(wid), word)
                break
        self.assertIsNotNone(pick)
        wid, word = pick
        self.db.pin_word(word_id=wid, word=word, source="search")
        today = "2026-08-12"
        self.db.upsert_review_state(wid, 3, 5, 2.5, today, 0, 0, 0,
                                    stability=5.0, difficulty=5.0, fsrs_state=2,
                                    last_review="2026-08-01", reps=3)
        due = self.db.due_words(did, today, 5000)
        self.assertIn(wid, [c["id"] for c in due])


if __name__ == "__main__":
    unittest.main()

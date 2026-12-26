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

    def test_collect_word_no_longer_creates_limbo_and_unpin_keeps_notebook(self):
        wid, word = find_words(self.db, "zhuanshengben", 1, learned=False)[0]
        r = self.db.collect_word(word, source="测试")
        self.assertTrue(r.get("collected"))
        self.assertIsNone(self.db.get_review_state(wid))
        rows, _ = self.db.collected_words(limit=200, offset=0, q=word)
        self.assertTrue(any((x.get("word") or "").lower() == word.lower() for x in rows))
        # F5：移出待学队列不再顺手把生词本删掉
        self.assertTrue(self.db.unpin_word(word))
        rows2, _ = self.db.collected_words(limit=200, offset=0, q=word)
        self.assertTrue(any((x.get("word") or "").lower() == word.lower() for x in rows2))
        self.assertFalse(any((x.get("word") or "").lower() == word.lower()
                             for x in self.db.list_pins()))
        # 显式移出生词本才移除
        self.assertTrue(self.db.delete_collected(word))
        rows3, _ = self.db.collected_words(limit=200, offset=0, q=word)
        self.assertFalse(any((x.get("word") or "").lower() == word.lower() for x in rows3))
        self.assertIsNone(self.db.get_review_state(wid))

    def _shared_words(self, n=1):
        rows = self.db._query(
            "SELECT w1.id, w1.word, w2.id FROM words w1 JOIN words w2"
            " ON LOWER(w1.word)=LOWER(w2.word)"
            " WHERE w1.deck_id=(SELECT id FROM decks WHERE key='zhongkao')"
            " AND w2.deck_id=(SELECT id FROM decks WHERE key='zhuanshengben')"
            " LIMIT 1000")
        out = []
        for a, word, b in rows:
            if eligibility.is_eligible(word):
                out.append((int(a), word, int(b)))
                if len(out) >= n:
                    break
        return out

    def test_f1_learned_on_zhongkao_resolves_to_that_row_no_second_state(self):
        zwid, word, swid = self._shared_words(1)[0]
        self.db.upsert_review_state(zwid, 3, 5, 2.5, "2099-01-01", 0, 0, 0,
                                    stability=5.0, difficulty=5.0, fsrs_state=2,
                                    last_review="2026-08-01", reps=3)
        from app.core.level import learned_count
        before_lc = learned_count(self.db)
        res = self.db.pin_word(word=word, source="search")
        self.assertEqual(res["word_id"], zwid)
        self.assertNotEqual(res["word_state"], "new")
        self.assertEqual(self.db._resolve_pin_word(word)["id"], zwid)
        self.assertEqual(learned_count(self.db), before_lc)
        s = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        card = [c for c in s["cards"] if c["word_id"] == zwid]
        self.assertTrue(card, "learned pin should be served as review")
        self.assertFalse(card[0]["is_new"])
        self.svc.answer(s["session_id"], zwid, 5, 0)
        # 不能在同词的另一行再建第二份 review_state
        self.assertIsNone(self.db.get_review_state(swid))
        cnt = self.db._query(
            "SELECT COUNT(*) FROM review_state r JOIN words w ON w.id=r.word_id"
            " WHERE LOWER(w.word)=LOWER(?)", (word,))[0][0]
        self.assertEqual(cnt, 1)
        # F8：pin 一个已学词不应让 learned_count 掉 1
        self.assertEqual(learned_count(self.db), before_lc)

    def test_f1_pending_pin_follows_state_learned_through_other_deck(self):
        zwid, word, swid = self._shared_words(1)[0]
        r = self.db.pin_word(word=word, source="search")
        self.assertEqual(r["word_state"], "new")
        self.db.upsert_review_state(zwid, 1, 1, 2.5, "2026-08-12", 0, 0, 0,
                                    stability=1.0, difficulty=5.0, fsrs_state=2,
                                    last_review="2026-08-12", reps=1)
        self.db.activate_pin(zwid, 0)
        pin = [p for p in self.db.list_pins() if p["word"].lower() == word.lower()][0]
        self.assertEqual(pin["state"], "active")
        self.assertEqual(pin["word_id"], zwid)

    def test_f4_limbo_pin_is_served_as_new_first_learn(self):
        # 找一个只在专升本出现的词，造空壳 review_state
        did = int(self.db._deck_id("zhuanshengben"))
        rows = self.db._query(
            "SELECT w.id, w.word FROM words w WHERE w.deck_id=?"
            " AND NOT EXISTS (SELECT 1 FROM words w2 WHERE w2.deck_id<>? AND LOWER(w2.word)=LOWER(w.word))"
            " LIMIT 300", (did, did))
        pick = next(((int(a), b) for a, b in rows if eligibility.is_eligible(b)), None)
        self.assertIsNotNone(pick)
        wid, word = pick
        self.db.upsert_review_state(wid, 0, 0, 2.5, "2026-08-12", 0, 0, 0)
        res = self.db.pin_word(word_id=wid, word=word, source="search")
        self.assertEqual(res["word_state"], "new")
        cards = self.db.pinned_cards("2026-08-12", 5)
        self.assertTrue(any(c["id"] == wid and c["_pin_new"] for c in cards))
        s = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        card = [c for c in s["cards"] if c["word_id"] == wid]
        self.assertTrue(card and card[0]["is_new"])
        self.svc.answer(s["session_id"], wid, 4, 0)
        ev = self.db._query(
            "SELECT event_type FROM session_answers WHERE session_id=? AND word_id=?"
            " ORDER BY id DESC LIMIT 1", (s["session_id"], wid))[0][0]
        self.assertEqual(ev, "first_learn")

    def test_f2_auto_collect_does_not_consume_deliberate_pin_cap(self):
        did = int(self.db._deck_id("zhongkao"))
        rows = self.db._query(
            "SELECT w.id, w.word FROM words w WHERE w.deck_id=?"
            " AND NOT EXISTS (SELECT 1 FROM review_state r WHERE r.word_id=w.id)"
            " LIMIT 600", (did,))
        picks, seen = [], set()
        for wid, word in rows:
            lw = (word or "").strip().lower()
            if not lw or lw in seen or lw in __import__("app.db", fromlist=["BLOCKED_WORDS"]).BLOCKED_WORDS:
                continue
            if not eligibility.is_eligible(word, 0) and len(word) < 4:
                continue
            if not self.db._rs_has_state(self.db.get_review_state(self.db._resolve_pin_word(lw)["id"])):
                picks.append((int(wid), word)); seen.add(lw)
            if len(picks) >= 61:
                break
        self.assertGreaterEqual(len(picks), 61)
        for _wid, word in picks[:60]:
            r = self.db.collect_word(word, source="真题错题·语法", auto=True)
            self.assertTrue(r.get("collected"), (word, r))
        r = self.db.pin_word(word=picks[60][1], source="search")
        self.assertEqual(r["status"], "created")
        auto = self.db._query(
            "SELECT COUNT(*) FROM learning_pins WHERE state='pending' AND source='auto'")[0][0]
        self.assertEqual(auto, 0)
        nb = self.db._query(
            "SELECT COUNT(*) FROM learning_pins WHERE source='notebook'"
            " AND state='released' AND collected=1")[0][0]
        self.assertGreaterEqual(nb, 50)
        self.assertEqual(
            self.db.pin_word(word=picks[60][1], source="auto")["code"], "invalid_source")

    def test_f2_collect_question_words_does_not_count_rejected_as_already(self):
        from unittest import mock
        from app.core import word_tools
        m = mock.Mock(return_value={"word": "zzzz", "collected": False,
                                    "code": "blocked", "reason": "x"})
        with mock.patch.object(word_tools, "extract_unknown_full",
                               return_value={"words": [{"word": "zzzz"}]}), \
             mock.patch.object(self.db, "collect_word", m):
            out = word_tools.collect_question_words(self.db, "zzzz", {}, "真题错题·测试")
        self.assertEqual(out["already"], 0)
        self.assertEqual(out["rejected"], 1)
        m.assert_called_once_with("zzzz", source="真题错题·测试", auto=True)

    def test_f9_auto_collect_by_id_is_notebook_only(self):
        wid, word = find_words(self.db, "zhuanshengben", 1, learned=False)[0]
        r = self.db.collect_word_by_id(wid, source="背单词自动收录·首次答错", auto=True)
        self.assertTrue(r.get("collected"))
        self.assertEqual(r.get("code"), "added_notebook")
        self.assertIsNone(self.db.get_review_state(wid))
        self.assertEqual([p for p in self.db.list_pins() if p["word"].lower() == word.lower()], [])
        pin = self.db._query(
            "SELECT state, source, collected FROM learning_pins WHERE word_key=?",
            (word.lower(),))[0]
        self.assertEqual((pin[0], pin[1], int(pin[2])), ("released", "notebook", 1))

    def test_f3_flag_off_collect_falls_back_to_notebook_only(self):
        import os
        wid, word = find_words(self.db, "zhuanshengben", 1, learned=False)[0]
        old = os.environ.get("VOCAFLASH_SEARCH_PIN")
        os.environ["VOCAFLASH_SEARCH_PIN"] = "0"
        try:
            r = self.db.collect_word(word, source="词库")
            self.assertTrue(r.get("collected"))
            self.assertIsNone(self.db.get_review_state(wid))
            pin = self.db._query(
                "SELECT state, source, collected FROM learning_pins WHERE word_key=?",
                (word.lower(),))[0]
            self.assertEqual((pin[0], pin[1], int(pin[2])), ("released", "notebook", 1))
            rows, _ = self.db.collected_words(limit=200, offset=0, q=word)
            self.assertTrue(any((x.get("word") or "").lower() == word.lower() for x in rows))
        finally:
            if old is None:
                os.environ.pop("VOCAFLASH_SEARCH_PIN", None)
            else:
                os.environ["VOCAFLASH_SEARCH_PIN"] = old

    def test_f6_blocked_word_rejected_on_pin_and_collect(self):
        rows = self.db._query(
            "SELECT word FROM words WHERE LOWER(word) IN ('this','because','which','should') LIMIT 1")
        self.assertTrue(rows)
        word = rows[0][0]
        r = self.db.pin_word(word=word, source="search")
        self.assertEqual(r["status"], "rejected")
        self.assertEqual(r.get("code"), "blocked")
        c = self.db.collect_word(word, source="词库")
        self.assertFalse(c.get("collected"))
        self.assertEqual(c.get("code"), "blocked")
        self.assertFalse(self.db._query(
            "SELECT 1 FROM learning_pins WHERE word_key=?", (word.lower(),)))

    def test_f7_spelling_pool_and_load_learned_include_pin_only_words(self):
        wid, word = find_words(self.db, "zhuanshengben", 1, learned=False)[0]
        self.db.collect_word(word, source="词库")
        spell = [x["word"].lower() for x in self.db.collected_spell_words()]
        self.assertIn(word.lower(), spell)
        from app.core.word_pipeline import load_learned
        self.assertIn(word.lower(), load_learned(self.db))

    def test_frontend_header_trigger_and_reason_contract(self):
        root = Path(__file__).resolve().parents[1] / "frontend" / "assets"
        js = (root / "vocab.js").read_text(encoding="utf-8")
        css = (root / "app.css").read_text(encoding="utf-8")
        self.assertIn('el.onclick = () => { openWord(w); };', js)
        self.assertIn('el.classList.add("pin-search")', js)
        self.assertIn("head.onclick", js)
        self.assertIn("rememberWord(w)", js)
        self.assertNotIn('rememberWord(w);\n        openWord(w);', js)
        self.assertIn("min-height: 44px", css)
        self.assertIn("r.reason", js)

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

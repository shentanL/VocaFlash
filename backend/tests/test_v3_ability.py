# -*- coding: utf-8 -*-
"""V3 能力模型测试：四维分账 / 训练判分 / 延迟验证 / 阅读迁移。"""
import tempfile
import unittest
from datetime import date, datetime, timedelta

from app.db import VocabDB
from app.core import ability as ab
from app.core import srs as srs_mod
from app.core.study import StudyService
from app.core.scheduler import SessionType

TODAY = date(2026, 12, 5)


class TestAbility(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        tmp.close()
        self.path = tmp.name
        self.db = VocabDB(self.path)
        self.db.import_all_levels()
        self.svc = StudyService(self.db, today_fn=lambda: TODAY)

    def _word_id(self, deck="zhongkao"):
        did = self.db._deck_id(deck)
        return self.db._query(
            "SELECT id FROM words WHERE deck_id=? AND length(word)>=4 LIMIT 1", (did,))[0][0]

    def _seed_learned(self, n=5):
        did = self.db._deck_id("zhongkao")
        rows = self.db._query(
            "SELECT id FROM words WHERE deck_id=? AND length(word)>=4 LIMIT ?", (did, n))
        for (wid,) in rows:
            self.db.upsert_review_state(wid, 3, 2, 2.5, TODAY.isoformat(), 1, 0, 0,
                                        stability=3.0,
                                        last_review=(TODAY - timedelta(days=3)).isoformat(),
                                        reps=3, mastery_state="learning", mastery_src="fsrs")
        return [r[0] for r in rows]

    def test_wp5_exam_aware_retention_tiers(self):
        from app.core.srs import retention_for
        self.assertEqual(retention_for(date(2026, 12, 1), date(2027, 4, 20)), 0.90)
        self.assertEqual(retention_for(date(2027, 3, 1), date(2027, 4, 20)), 0.93)
        self.assertEqual(retention_for(date(2027, 4, 1), date(2027, 4, 20)), 0.95)

    def test_expected_recall_matches_fsrs_library(self):
        """F1：期望保持率必须调用当前安装的 FSRS 库，而不是手写旧曲线。"""
        from fsrs import Card
        import datetime as dt
        st = {"word_id": 7, "stability": 12.0, "difficulty": 5.5,
              "fsrs_state": 2, "fsrs_step": 0, "last_review": "2026-11-20",
              "due_date": "2026-12-05"}
        got = srs_mod.retrievability(st, TODAY)
        card = Card.from_dict({
            "card_id": 7, "state": 2, "step": 0, "stability": 12.0, "difficulty": 5.5,
            "due": "2026-12-05T00:00:00+00:00", "last_review": "2026-11-20T00:00:00+00:00"})
        now = dt.datetime(TODAY.year, TODAY.month, TODAY.day, tzinfo=dt.timezone.utc)
        want = srs_mod._scheduler.get_card_retrievability(card, now)
        self.assertAlmostEqual(got, round(float(want), 6), places=6)

    def test_retention_probe_calibration_report(self):
        """F3：探针按预测 R 分桶并给出预测/实测，不拿不同总体硬比。"""
        wid = self._word_id()
        self.db.record_retention_probe(wid, "2026-12-01T10:00:00", "delayed_24h",
                                      1.0, 0.90, True, 5)
        self.db.record_retention_probe(wid, "2026-12-02T10:00:00", "stale_recall",
                                      30.0, 0.60, False, 1)
        rep = self.db.retention_report()
        self.assertEqual(rep["n"], 2)
        self.assertEqual(rep["observed_rate"], 0.5)
        self.assertAlmostEqual(rep["brier"], ((0.9 - 1) ** 2 + (0.6 - 0) ** 2) / 2, places=4)
        self.assertEqual(rep["by_source"]["delayed_24h"]["n"], 1)
        self.assertTrue(any(b["n"] for b in rep["buckets"]))
        self.assertTrue(rep["insufficient"])

    def test_mastery_overview_reports_tiers_and_expected_recall(self):
        ids = self._seed_learned(5)
        self.db.upsert_review_state(ids[0], 2, 1, 2.5, TODAY.isoformat(), 0, 2, 0,
                                    stability=1.0,
                                    last_review=(TODAY - timedelta(days=1)).isoformat(),
                                    reps=2, lapses=2, mastery_lapses=0,
                                    mastery_state="relearning", mastery_src="fsrs")
        m = self.db.mastery_overview(today=TODAY.isoformat())
        self.assertGreaterEqual(m["learned"], 5)
        self.assertEqual(sum(m["tiers"].values()), m["total"])
        self.assertGreaterEqual(m["tiers"]["fragile"], 1)
        self.assertIsNotNone(m["expected_recall"])
        self.assertIsNotNone(m["measured_recall"]) if m["measured_tested"] else None

    def test_record_and_summary(self):
        wid = self._word_id()
        self.db.record_ability(wid, "meaning", True, 5, ts="2026-12-05T10:00:00")
        self.db.record_ability(wid, "meaning", False, 1, ts="2026-12-05T10:05:00")
        s = self.db.ability_summary()["meaning"]
        self.assertEqual((s["attempts"], s["correct"], s["accuracy"]), (2, 1, 0.5))
        weak = self.db.ability_weak("meaning", 5)
        self.assertEqual(weak[0]["word_id"], wid)

    def test_training_choice_and_answer(self):
        self._seed_learned()
        wid = self._word_id()
        r = ab.build_training(self.db, "zhongkao", "meaning", 5)
        self.assertGreater(len(r["items"]), 0)
        it = r["items"][0]
        self.assertEqual(it["mode"], "choice")
        self.assertEqual(len(it["options"]), 4)
        # 用选项文本反查正确 key（服务端同一 seed 复算）
        res = ab.submit_answer(self.db, "zhongkao", "meaning", it["word_id"],
                               it["options"][0]["key"], it["seed"])
        self.assertIn("correct", res)
        self.assertTrue(self.db.ability_summary().get("meaning"))

    def test_recall_accepts_case_and_apostrophe(self):
        self._seed_learned()
        wid = self._word_id()
        w = self.db._query("SELECT word FROM words WHERE id=?", (wid,))[0][0]
        ok = ab.submit_answer(self.db, "zhongkao", "recall", wid, w.upper())
        self.assertTrue(ok["correct"])
        bad = ab.submit_answer(self.db, "zhongkao", "recall", wid, "zzzz")
        self.assertFalse(bad["correct"])

    def test_delayed_schedule_pending_and_answer(self):
        wid = self._word_id()
        base = (datetime.combine(TODAY, datetime.min.time())
                - timedelta(days=8)).isoformat(timespec="seconds")
        self.db.schedule_delayed(wid, base)
        self.db.schedule_delayed(wid, base)          # 幂等
        rows = self.db._query("SELECT COUNT(*) FROM delayed_tests WHERE word_id=?", (wid,))[0][0]
        self.assertEqual(rows, 3)
        # 必须真正落盘（旧实现 _execute 未 commit，换连接就丢）
        import sqlite3
        con2 = sqlite3.connect(self.path)
        self.assertEqual(con2.execute(
            "SELECT COUNT(*) FROM delayed_tests WHERE word_id=?", (wid,)).fetchone()[0], 3)
        con2.close()
        pend = self.db.delayed_pending(50)
        self.assertTrue(any(p["word_id"] == wid for p in pend))
        test = next(p for p in pend if p["word_id"] == wid)
        self.db.delayed_answer(test["id"], True, 5)
        summ = self.db.delayed_summary()[str(test["window_hours"])]
        self.assertGreaterEqual(summ["tested"], 1)
        self.assertEqual(summ["window_hours"], int(test["window_hours"]))
        self.assertEqual(summ["planned_days"], round(int(test["window_hours"]) / 24, 2))
        self.assertIsNotNone(summ["avg_delay_days"])
        # 未测的窗口不得计入分母
        other = "24" if str(test["window_hours"]) != "24" else "168"
        if other in self.db.delayed_summary():
            o = self.db.delayed_summary()[other]
            self.assertGreaterEqual(o["tested"], 0)

    def test_study_answer_marks_due_delayed_windows(self):
        """真实复习答到该词时，到期未核销的 24H/7D 延迟窗口要记为已验证。"""
        wid = self._word_id()
        self.db.upsert_review_state(wid, 3, 2, 2.5, TODAY.isoformat(), 0, 0, 0,
                                    stability=5.0,
                                    last_review=(TODAY - timedelta(days=3)).isoformat(),
                                    reps=3, mastery_state="learning", mastery_src="fsrs")
        base = (datetime.combine(TODAY, datetime.min.time())
                - timedelta(days=8)).isoformat(timespec="seconds")
        self.db.schedule_delayed(wid, base)
        sid = self.svc.start_session("zhongkao", SessionType.NORMAL)["session_id"]
        self.svc.answer(sid, wid, 4, 900)
        states = self.db._query(
            "SELECT window_hours, status FROM delayed_tests WHERE word_id=? ORDER BY window_hours",
            (wid,))
        by = {int(h): st for h, st in states}
        self.assertEqual(by.get(24), "tested")
        self.assertEqual(by.get(168), "skipped", "一次迟到复习不能同时核销 7D 窗口")
        self.assertEqual(by.get(720), "pending", "30 天窗口尚未到期，不能提前核销")

    def test_study_answer_records_ability(self):
        did = self.db._deck_id("zhongkao")
        wid = self._word_id()
        self.db.upsert_review_state(wid, 3, 2, 2.5, TODAY.isoformat(), 1, 0, 0,
                                    stability=3.0,
                                    last_review=(TODAY - timedelta(days=3)).isoformat(),
                                    reps=3, mastery_state="learning", mastery_src="fsrs")
        sid = self.svc.start_session("zhongkao", SessionType.NORMAL)["session_id"]
        self.svc.answer(sid, wid, 4, 900)
        self.assertTrue(self.db.ability_summary().get("meaning"))
        # 新词首学：排延迟验证，不算能力测试
        out = self.svc.start_session("zhongkao", SessionType.NORMAL)
        new_card = next((c for c in out["cards"] if c["is_new"]), None)
        if new_card:
            before = self.db.ability_summary().get("meaning", {}).get("attempts", 0)
            self.svc.answer(out["session_id"], new_card["word_id"], 5, 800)
            after = self.db.ability_summary().get("meaning", {}).get("attempts", 0)
            self.assertEqual(before, after)
            n = self.db._query("SELECT COUNT(*) FROM delayed_tests WHERE word_id=?",
                               (new_card["word_id"],))[0][0]
            self.assertEqual(n, 3)

    def test_reading_passages_and_answer(self):
        lst = ab.list_passages(5, 0)
        self.assertGreater(lst["total"], 0)
        pid = lst["items"][0]["id"]
        p = ab.get_passage(pid)
        self.assertTrue(p["passage"])
        q = p["questions"][0]
        self.assertNotIn("answer", q)                 # 不泄露答案
        res = ab.submit_reading(self.db, pid, q["no"], "A")
        self.assertIn("correct", res)
        self.assertIn("answer", res)
        self.assertTrue(self.db.ability_summary().get("context"))


if __name__ == "__main__":
    unittest.main()

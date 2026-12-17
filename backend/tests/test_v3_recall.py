# -*- coding: utf-8 -*-
"""V3 老词回访卡测试（2026-12-01 用户反馈「最开始的单词迟迟不出现」）。

规则：每轮复习配额预留约 15%（≥5 张）给 ≥21 天没复习过的词（含已掌握），
按 last_review 升序取最久没见的，放在复习队列最前；回访卡按正式复习处理。
"""
import tempfile
import unittest
from datetime import date, timedelta

from app.db import VocabDB
from app.core.study import StudyService
from app.core.scheduler import SessionType

TODAY = date(2026, 12, 1)


class TestRecallCards(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        tmp.close()
        self.db = VocabDB(tmp.name)
        self.db.import_all_levels()
        self.svc = StudyService(self.db, today_fn=lambda: TODAY)

    def _words(self, n, deck="zhongkao"):
        did = self.db._deck_id(deck)
        rows = self.db._query(
            "SELECT id, word FROM words WHERE deck_id=? AND length(word)>=4 LIMIT ?", (did, n))
        return rows

    def _seed(self, wid, last_review, interval, mastered, stability=10.0, due=None):
        self.db.upsert_review_state(
            wid, 5, interval, 2.5, due or last_review, 5, 0, mastered,
            stability=stability, difficulty=3.0, fsrs_state=2,
            last_review=last_review, reps=5,
            mastery_state="long_term" if mastered else "learning", mastery_src="fsrs")

    def test_stale_words_oldest_first_and_cutoff(self):
        ws = self._words(6)
        # 3 个很老的词（60/90/120 天前），2 个近词，1 个已掌握老词
        self._seed(ws[0][0], (TODAY - timedelta(days=60)).isoformat(), 30, 0)
        self._seed(ws[1][0], (TODAY - timedelta(days=90)).isoformat(), 40, 1)
        self._seed(ws[2][0], (TODAY - timedelta(days=120)).isoformat(), 50, 1)
        self._seed(ws[3][0], (TODAY - timedelta(days=2)).isoformat(), 3, 0)
        self._seed(ws[4][0], (TODAY - timedelta(days=5)).isoformat(), 4, 0)
        cutoff = (TODAY - timedelta(days=21)).isoformat()
        did = self.db._deck_id("zhongkao")
        got = self.db.stale_words(did, cutoff, 10)
        ids = [g["id"] for g in got]
        # 最久没见的排最前
        self.assertEqual(ids[0], ws[2][0])
        self.assertEqual(ids[1], ws[1][0])
        self.assertEqual(ids[2], ws[0][0])
        # ≥21 天阈值：近词不得进入
        self.assertNotIn(ws[3][0], ids)
        self.assertNotIn(ws[4][0], ids)
        # 已掌握词也包含
        self.assertIn(ws[1][0], ids)

    def test_session_contains_recall_cards(self):
        ws = self._words(10)
        for i, (wid, _w) in enumerate(ws):
            self._seed(wid, (TODAY - timedelta(days=200 - i)).isoformat(), 30, 1)
        out = self.svc.start_session("zhongkao", SessionType.NORMAL)
        plan = out["plan"]
        recalls = [c for c in out["cards"] if c.get("is_recall")]
        # 老词必须进队（V2.1：配额是上限，已掌握占比 ≤50% 时实际数可能少于配额）
        self.assertGreaterEqual(plan["recall_words"], 1)
        self.assertEqual(len(recalls), plan["recall_words"])
        mastered = sum(1 for c in recalls
                       if (self.db.get_review_state(c["word_id"]) or {}).get("mastered"))
        target = plan.get("recall_target") or plan["recall_words"]
        self.assertLessEqual(mastered, max(1, (target + 1) // 2))
        # 回访卡排在复习块最前（新词卡在最后）
        first_new = next((i for i, c in enumerate(out["cards"]) if c.get("is_new")), len(out["cards"]))
        self.assertTrue(all(i < first_new for i, c in enumerate(out["cards"]) if c.get("is_recall")))

    def test_recall_answer_is_formal(self):
        ws = self._words(10)
        for i, (wid, _w) in enumerate(ws):
            self._seed(wid, (TODAY - timedelta(days=300 - i)).isoformat(), 90, 1,
                       due=(TODAY + timedelta(days=30)).isoformat())
        out = self.svc.start_session("zhongkao", SessionType.NORMAL)
        c = next(c for c in out["cards"] if c.get("is_recall"))
        wid = c["word_id"]
        before = self.db.get_review_state(wid)
        self.assertGreater(str(before["due_date"]), TODAY.isoformat())  # 未到期
        self.svc.answer(out["session_id"], wid, 5, 900)
        after = self.db.get_review_state(wid)
        # 正式复习：last_review 更新到今天，且状态仍是 long_term（答对不降级）
        self.assertEqual(after["last_review"], TODAY.isoformat())
        self.assertEqual(after["mastery_state"], "long_term")
        # F3：回访卡作答也要记录为保持探针
        rep = self.db.retention_report()
        self.assertGreaterEqual(rep["by_source"].get("stale_recall", {}).get("n", 0), 1)

    def test_recall_wrong_demotes(self):
        """回访卡答错 → relearning（真正把遗忘的老词拉回队列）。"""
        ws = self._words(10)
        for i, (wid, _w) in enumerate(ws):
            self._seed(wid, (TODAY - timedelta(days=400 - i)).isoformat(), 90, 1)
        out = self.svc.start_session("zhongkao", SessionType.NORMAL)
        c = next(c for c in out["cards"] if c.get("is_recall"))
        self.svc.answer(out["session_id"], c["word_id"], 1, 3000)
        st = self.db.get_review_state(c["word_id"])
        self.assertEqual(st["mastery_state"], "relearning")
        self.assertEqual(st["mastered"], 0)


if __name__ == "__main__":
    unittest.main()

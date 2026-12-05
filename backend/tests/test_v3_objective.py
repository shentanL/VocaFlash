# -*- coding: utf-8 -*-
"""V3 B2 评分校准测试：客观行为列（first_try/attempts/saw_answer/hints）。"""
import tempfile
import unittest
from datetime import date, timedelta

from app.db import VocabDB
from app.core.study import StudyService
from app.core.scheduler import SessionType

TODAY = date(2026, 12, 1)


class TestObjectiveBehaviorColumns(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        tmp.close()
        self.db = VocabDB(tmp.name)
        self.db.import_all_levels()
        self.svc = StudyService(self.db, today_fn=lambda: TODAY)

    def _due_word(self, deck="zhongkao"):
        did = self.db._deck_id(deck)
        rows = self.db._query(
            "SELECT w.id, w.word FROM words w WHERE w.deck_id=? AND length(w.word)>=4 LIMIT 1",
            (did,))
        wid, wd = rows[0]
        self.db.upsert_review_state(wid, 3, 2, 2.5, TODAY.isoformat(), 2, 0, 0,
                                    stability=4.0, difficulty=3.0, fsrs_state=2,
                                    last_review=(TODAY - timedelta(days=2)).isoformat(),
                                    reps=3, mastery_state="learning", mastery_src="fsrs")
        return wid

    def _get_row(self, wid):
        rows = self.db._query(
            "SELECT first_try_correct, attempts, saw_answer, hints_used FROM session_answers"
            " WHERE word_id=? ORDER BY id DESC LIMIT 1", (wid,))
        return rows[0]

    def test_objective_fields_stored(self):
        wid = self._due_word()
        sid = self.svc.start_session("zhongkao", SessionType.NORMAL)["session_id"]
        # 模拟「第一次就拼对」的门禁卡
        self.svc.answer(sid, wid, 5, 1200, "", first_try_correct=1, attempts=1,
                        saw_answer=0, hints_used=0)
        self.assertEqual(self._get_row(wid), (1, 1, 0, 0))

    def test_objective_fields_saw_answer(self):
        wid = self._due_word()
        sid = self.svc.start_session("zhongkao", SessionType.NORMAL)["session_id"]
        # 模拟「错 1 次后看答案」
        self.svc.answer(sid, wid, 1, 3000, "wrrrong", first_try_correct=0, attempts=2,
                        saw_answer=1, hints_used=0)
        self.assertEqual(self._get_row(wid), (0, 2, 1, 0))

    def test_legacy_defaults(self):
        """不传客观字段 → 默认 -1/1/0/0，向后兼容。"""
        wid = self._due_word()
        sid = self.svc.start_session("zhongkao", SessionType.NORMAL)["session_id"]
        self.svc.answer(sid, wid, 4, 800)
        self.assertEqual(self._get_row(wid), (-1, 1, 0, 0))


if __name__ == "__main__":
    unittest.main()

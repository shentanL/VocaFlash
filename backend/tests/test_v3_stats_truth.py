# -*- coding: utf-8 -*-
"""数据真实性：结算幂等 + 每日统计与逐卡记录一致（2026-12-03）。

背景：`daily_stats` 曾因同一会话被重复结算而累加两次（12-01 多算 13 张新词）；
且历史库中存在 26 天「完全相同的 59/120/179/0」行（脚本化数据），已隔离到
`daily_stats_quarantine`。本测试锁住两点：
  1. 同一会话多次结算只写一次；
  2. 每日统计 = 该日逐卡答题记录之和。
"""
import tempfile
import unittest
from datetime import date

from app.db import VocabDB
from app.core.study import StudyService
from app.core.scheduler import SessionType

TODAY = date(2026, 12, 1)


class TestStatsTruth(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        tmp.close()
        self.db = VocabDB(tmp.name)
        self.db.import_all_levels()
        self.svc = StudyService(self.db, today_fn=lambda: TODAY)

    def _start_and_answer(self, n=3):
        out = self.svc.start_session("zhongkao", SessionType.NORMAL)
        sid = out["session_id"]
        for c in out["cards"][:n]:
            self.svc.answer(sid, c["word_id"], 4, 1000)
        return sid

    def test_settle_is_idempotent(self):
        sid = self._start_and_answer(3)
        sess = self.db.get_session(sid)
        self.assertEqual(sess["settled_at"], "")
        self.svc._settle_answers(sess)
        d1 = self.db.get_daily_stats(TODAY.isoformat())
        self.svc._settle_answers(sess)              # 再结算一次
        sess2 = self.db.get_session(sid)
        self.svc._settle_answers(sess2)             # 重新取会话再结算一次
        d2 = self.db.get_daily_stats(TODAY.isoformat())
        self.assertEqual((d1["new_count"], d1["review_count"], d1["correct"]),
                         (d2["new_count"], d2["review_count"], d2["correct"]))
        self.assertNotEqual(sess2["settled_at"], "")

    def test_daily_matches_answers(self):
        sid = self._start_and_answer(4)
        self.svc._settle_answers(self.db.get_session(sid))
        day = self.db.get_daily_stats(TODAY.isoformat())
        rows = self.db._query(
            "SELECT COUNT(*), SUM(CASE WHEN is_new=1 THEN 1 ELSE 0 END),"
            " SUM(CASE WHEN is_new=0 THEN 1 ELSE 0 END),"
            " SUM(CASE WHEN quality>=3 THEN 1 ELSE 0 END)"
            " FROM session_answers WHERE date(answered_at)=?", (TODAY.isoformat(),))[0]
        self.assertEqual(day["new_count"], rows[1] or 0)
        self.assertEqual(day["review_count"], rows[2] or 0)
        self.assertEqual(day["correct"], rows[3] or 0)


if __name__ == "__main__":
    unittest.main()

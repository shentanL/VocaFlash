# -*- coding: utf-8 -*-
"""数据完整性审计测试（2026-12-03）。

锁住审计能力本身：干净库无违规；篡改数据必须被检出（A1/A2/A3）。
"""
import sqlite3
import tempfile
import unittest
from datetime import date

from app.db import VocabDB
from app.core.study import StudyService
from app.core.scheduler import SessionType
from app.core.audit import audit, summary

TODAY = date(2026, 12, 1)


class TestAudit(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        tmp.close()
        self.path = tmp.name
        self.db = VocabDB(self.path)
        self.db.import_all_levels()

    def _conn(self):
        return sqlite3.connect(self.path)

    def test_clean_after_normal_study(self):
        svc = StudyService(self.db, today_fn=lambda: TODAY)
        out = svc.start_session("zhongkao", SessionType.NORMAL)
        for c in out["cards"][:3]:
            svc.answer(out["session_id"], c["word_id"], 4, 900)
        svc._settle_answers(self.db.get_session(out["session_id"]))
        v = audit(self._conn())
        self.assertEqual([x for x in v if x["severity"] == "error"], [],
                         f"干净库不应有 error 级违规: {v[:3]}")

    def test_detects_duplicate_rows(self):
        con = self._conn()
        for d in ("2026-11-01", "2026-11-02", "2026-11-03"):
            con.execute("INSERT INTO daily_stats(date,new_count,review_count,correct,wrong)"
                        " VALUES(?,59,120,179,0)", (d,))
        con.commit()
        codes = {x["code"] for x in audit(con)}
        self.assertIn("A2_DUPLICATE_ROWS", codes)

    def test_detects_daily_mismatch(self):
        svc = StudyService(self.db, today_fn=lambda: TODAY)
        out = svc.start_session("zhongkao", SessionType.NORMAL)
        for c in out["cards"][:2]:
            svc.answer(out["session_id"], c["word_id"], 4, 900)
        sid = out["session_id"]
        svc._settle_answers(self.db.get_session(sid))
        self.db.end_session(sid, TODAY.isoformat() + "T12:00:00")  # 收尾后 A3 才参与比对
        con = self._conn()
        con.execute("UPDATE daily_stats SET correct=correct+5 WHERE date=?", (TODAY.isoformat(),))
        con.commit()
        codes = {x["code"] for x in audit(con)}
        self.assertIn("A1_DAILY_INTERNAL", codes)   # 内部先对不上
        self.assertIn("A3_MISMATCH", codes)         # 与逐卡记录也对不上

    def test_summary(self):
        s = summary([{"code": "X", "severity": "error", "detail": ""},
                     {"code": "Y", "severity": "warn", "detail": ""}])
        self.assertEqual((s["total"], s["errors"], s["warnings"], s["clean"]), (2, 1, 1, False))


if __name__ == "__main__":
    unittest.main()

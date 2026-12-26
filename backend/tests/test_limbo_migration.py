# -*- coding: utf-8 -*-
"""D7 limbo_migration 工具测试（严格证据过滤、归档、回滚、sibling 状态）。"""
import os
import sqlite3
import tempfile
import unittest

from app.core import limbo_migration as lm


SCHEMA = """
CREATE TABLE decks(id INTEGER PRIMARY KEY, key TEXT);
CREATE TABLE words(id INTEGER PRIMARY KEY, word TEXT, deck_id INTEGER);
CREATE TABLE review_state(
  word_id INTEGER PRIMARY KEY, n INTEGER DEFAULT 0, interval_days INTEGER DEFAULT 0,
  ease REAL DEFAULT 2.5, due_date TEXT DEFAULT '', consecutive_correct INTEGER DEFAULT 0,
  consecutive_wrong INTEGER DEFAULT 0, mastered INTEGER DEFAULT 0, stability REAL DEFAULT 0,
  difficulty REAL DEFAULT 0, fsrs_state INTEGER DEFAULT 1, fsrs_step INTEGER DEFAULT 0,
  last_review TEXT DEFAULT '', reps INTEGER DEFAULT 0, lapses INTEGER DEFAULT 0,
  mastery_lapses INTEGER DEFAULT 0, mastery_state TEXT DEFAULT 'learning',
  collected INTEGER DEFAULT 0);
CREATE TABLE learning_pins(
  id INTEGER PRIMARY KEY AUTOINCREMENT, word_key TEXT UNIQUE NOT NULL,
  word_id INTEGER NOT NULL DEFAULT 0, source TEXT DEFAULT 'search',
  collected INTEGER DEFAULT 0, state TEXT DEFAULT 'pending',
  created_at TEXT DEFAULT '', updated_at TEXT DEFAULT '', released_at TEXT DEFAULT '');
CREATE TABLE session_cards(id INTEGER PRIMARY KEY AUTOINCREMENT, word_id INTEGER);
"""


class TestLimboMigration(unittest.TestCase):
    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        self.db = sqlite3.connect(self.path)
        self.db.executescript(SCHEMA)
        self.db.executemany("INSERT INTO decks(id,key) VALUES(?,?)", [(1, "zhongkao"), (2, "zhuanshengben")])
        # words: alpha only zhongkao; beta both; gamma both; delta both
        self.db.executemany("INSERT INTO words(id,word,deck_id) VALUES(?,?,?)", [
            (10, "alpha", 1), (20, "beta", 1), (21, "beta", 2),
            (30, "gamma", 1), (31, "gamma", 2),
            (40, "delta", 1), (41, "delta", 2),
        ])
        self.db.commit()
        self.db.close()

    def tearDown(self):
        try:
            os.unlink(self.path)
        except OSError:
            pass

    def _conn(self):
        return lm._open(self.path)

    def test_strict_evidence_and_archive_and_notebook(self):
        c = self._conn()
        # alpha: 空壳 + collected=1，无证据 → 迁移建 pin
        c.execute("INSERT INTO review_state(word_id,collected) VALUES(10,1)")
        # beta(zhongkao): 空壳 + session_cards 证据 → 必须保留
        c.execute("INSERT INTO review_state(word_id,collected) VALUES(20,1)")
        c.execute("INSERT INTO session_cards(word_id) VALUES(20)")
        rep = lm.report(c)
        self.assertEqual(rep["candidates"], 1)
        self.assertEqual(rep["empty_rows_blocked_by_evidence"].get("session_cards"), 1)
        self.assertTrue(lm.apply_batch(c, "B1", dry_run=True)["dry_run"])
        self.assertEqual(c.execute("SELECT COUNT(*) FROM review_state").fetchone()[0], 2)
        out = lm.apply_batch(c, "B1")
        self.assertEqual(out["candidates"], 1)
        self.assertEqual(out["pins_created"], 1)
        self.assertIsNone(c.execute("SELECT 1 FROM review_state WHERE word_id=10").fetchone())
        self.assertIsNotNone(c.execute("SELECT 1 FROM review_state WHERE word_id=20").fetchone())
        self.assertEqual(c.execute("SELECT COUNT(*) FROM review_state_limbo_archive").fetchone()[0], 1)
        pin = c.execute("SELECT word_key, state, source, collected FROM learning_pins").fetchone()
        self.assertEqual(pin, ("alpha", "pending", "legacy_collect", 1))
        # 幂等
        self.assertEqual(lm.apply_batch(c, "B2")["candidates"], 0)
        # rollback 恢复归档行并移除新建 pin
        rb = lm.rollback_batch(c, "B1")
        self.assertEqual(rb["archived_pending"], 1)
        self.assertIsNotNone(c.execute("SELECT 1 FROM review_state WHERE word_id=10").fetchone())
        self.assertIsNone(c.execute("SELECT 1 FROM learning_pins").fetchone())
        c.close()

    def test_sibling_real_state_owns_notebook_flag(self):
        c = self._conn()
        c.execute("INSERT INTO review_state(word_id,collected) VALUES(30,1)")
        # beta-like: gamma 的专升本行已有真实状态
        c.execute("INSERT INTO review_state(word_id,reps,n,interval_days,collected) VALUES(31,2,2,3,0)")
        out = lm.apply_batch(c, "B1")
        self.assertEqual(out["notebook_via_sibling_row"], 1)
        self.assertEqual(out["pins_created"], 0)
        self.assertEqual(c.execute("SELECT collected FROM review_state WHERE word_id=31").fetchone()[0], 1)
        self.assertIsNone(c.execute("SELECT 1 FROM review_state WHERE word_id=30").fetchone())
        c.close()

    def test_existing_released_pin_reactivated_and_rollback(self):
        c = self._conn()
        c.execute("INSERT INTO review_state(word_id,collected) VALUES(40,1)")
        c.execute(
            "INSERT INTO learning_pins(word_key,word_id,source,collected,state,released_at)"
            " VALUES('delta',40,'search',0,'released','2026-01-01')")
        out = lm.apply_batch(c, "B1")
        self.assertEqual(out["pins_reactivated"], 1)
        pin = c.execute(
            "SELECT state, source, collected, word_id, released_at FROM learning_pins").fetchone()
        self.assertEqual(pin, ("pending", "legacy_collect", 1, 41, ""))
        lm.rollback_batch(c, "B1")
        pin2 = c.execute(
            "SELECT state, source, collected, word_id, released_at FROM learning_pins").fetchone()
        self.assertEqual(pin2, ("released", "search", 0, 40, "2026-01-01"))
        self.assertIsNotNone(c.execute("SELECT 1 FROM review_state WHERE word_id=40").fetchone())
        c.close()

    def test_evidence_tables_discovered(self):
        c = self._conn()
        self.assertIn("session_cards", lm.evidence_tables(c))
        c.close()


if __name__ == "__main__":
    unittest.main()

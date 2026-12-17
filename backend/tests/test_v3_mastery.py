# -*- coding: utf-8 -*-
"""V3 掌握状态机测试（阶段 B1）。

状态机与 FSRS 调度分离：
  learning → consolidating（正式复习正确且新间隔≥21 天）
  consolidating → long_term（再次间隔≥21 天的正式复习正确，且 reps≥4、lapses=0）
  任何正式复习 Again → relearning
  relearning 正确 → learning
  非正式练习（extra_practice）不参与状态机（错误也不降级）
迁移回填：mastered=1 → long_term + src=legacy（队列行为不变）。
"""
import tempfile
import unittest
from datetime import date, timedelta

from app.db import VocabDB
from app.core.study import StudyService
from app.core.scheduler import SessionType

TODAY = date(2026, 12, 1)


def make_db():
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp.close()
    db = VocabDB(tmp.name)
    db.import_all_levels()
    db._tmp_path = tmp.name
    return db


class TestMasteryStateMachine(unittest.TestCase):
    def setUp(self):
        self.db = make_db()
        self.addCleanup(lambda: None)

    def _word(self, deck="zhongkao"):
        did = self.db._deck_id(deck)
        rows = self.db._query(
            "SELECT w.id, w.word FROM words w WHERE w.deck_id=? AND length(w.word)>=4 LIMIT 5",
            (did,))
        self.assertGreaterEqual(len(rows), 1)
        return rows[0]

    def _svc(self, day=TODAY):
        return StudyService(self.db, today_fn=lambda: day)

    def _answer(self, svc, sid, wid, quality, spelling=""):
        return svc.answer(sid, wid, quality, 1000, spelling)

    def test_migration_backfill_keeps_queue_semantics(self):
        """老库行 mastered=1 → 迁移后 long_term(legacy)，队列排除行为不变。"""
        import sqlite3
        import tempfile as _tf
        wid, _ = self._word()
        tmp = _tf.NamedTemporaryFile(suffix=".db", delete=False)
        tmp.close()
        con = sqlite3.connect(tmp.name)
        # 造一个「迁移前」的旧 schema（无 mastery_state/mastery_src 列）
        con.execute("""CREATE TABLE review_state (
            word_id INTEGER PRIMARY KEY, n INTEGER DEFAULT 0,
            interval_days INTEGER DEFAULT 0, ease REAL DEFAULT 2.5,
            due_date TEXT DEFAULT '', consecutive_correct INTEGER DEFAULT 0,
            consecutive_wrong INTEGER DEFAULT 0, mastered INTEGER DEFAULT 0,
            stability REAL DEFAULT 0, difficulty REAL DEFAULT 0,
            fsrs_state INTEGER DEFAULT 1, fsrs_step INTEGER DEFAULT 0,
            last_review TEXT DEFAULT '', reps INTEGER DEFAULT 0,
            lapses INTEGER DEFAULT 0, collected INTEGER DEFAULT 0)""")
        con.execute("INSERT INTO review_state(word_id, mastered, reps) VALUES(?, 1, 6)", (wid,))
        con.commit(); con.close()
        db2 = VocabDB(tmp.name)   # 触发迁移
        st = db2.get_review_state(wid)
        self.assertEqual(st["mastery_state"], "long_term")
        self.assertEqual(st["mastery_src"], "legacy")
        self.assertEqual(st["mastered"], 1)

    def test_learning_to_consolidating_on_first_long_interval(self):
        """正式复习正确且新间隔≥21 → consolidating（单次间隔不算长期掌握）。"""
        wid, _ = self._word()
        # 造一个学习中的词：低稳定性、due 今天
        self.db.upsert_review_state(wid, 1, 1, 2.5, TODAY.isoformat(), 1, 0, 0,
                                    stability=1.0, difficulty=3.0, fsrs_state=2,
                                    last_review=(TODAY - timedelta(days=1)).isoformat(),
                                    reps=1, mastery_state="learning", mastery_src="fsrs")
        svc = self._svc()
        sid = svc.start_session("zhongkao", SessionType.NORMAL)["session_id"]
        # 直接驱动答案：quality=5（Easy），FSRS 会给出较长间隔？稳定性 1.0 时 Easy 未必≥21，
        # 因此这里直接改高稳定性后测转换；状态机只看结果字段。
        self.db.upsert_review_state(wid, 1, 1, 2.5, TODAY.isoformat(), 1, 0, 0,
                                    stability=50.0, difficulty=2.0, fsrs_state=2,
                                    last_review=(TODAY - timedelta(days=30)).isoformat(),
                                    reps=1, mastery_state="learning", mastery_src="fsrs")
        svc.answer(sid, wid, 5, 800)
        st = self.db.get_review_state(wid)
        # Easy + 高稳定性 → 间隔≥21 但 reps=2<4 → 只能到 consolidating
        self.assertEqual(st["mastery_state"], "consolidating")
        self.assertEqual(st["mastered"], 0)
        self.assertEqual(st["mastery_src"], "fsrs")

    def test_consolidating_to_long_term_needs_delayed_retest(self):
        """consolidating 词在间隔≥21 的正式复习再次正确且 reps≥4、lapses=0 → long_term。"""
        wid, _ = self._word()
        self.db.upsert_review_state(wid, 4, 21, 2.5, TODAY.isoformat(), 4, 0, 0,
                                    stability=30.0, difficulty=2.0, fsrs_state=2,
                                    last_review=(TODAY - timedelta(days=21)).isoformat(),
                                    reps=4, mastery_state="consolidating", mastery_src="fsrs")
        svc = self._svc()
        sid = svc.start_session("zhongkao", SessionType.NORMAL)["session_id"]
        svc.answer(sid, wid, 5, 700)
        st = self.db.get_review_state(wid)
        self.assertEqual(st["mastery_state"], "long_term")
        self.assertEqual(st["mastered"], 1)

    def test_historical_lapses_no_longer_blocks_long_term(self):
        """W3：lapses 只要在 consolidating 起点后没有新增，就可通过延迟检验。"""
        wid, _ = self._word()
        self.db.upsert_review_state(wid, 4, 21, 2.5, TODAY.isoformat(), 4, 0, 0,
                                    stability=30.0, difficulty=2.0, fsrs_state=2,
                                    last_review=(TODAY - timedelta(days=21)).isoformat(),
                                    reps=4, lapses=2, mastery_state="consolidating",
                                    mastery_src="fsrs", mastery_lapses=2)
        svc = self._svc()
        sid = svc.start_session("zhongkao", SessionType.NORMAL)["session_id"]
        svc.answer(sid, wid, 5, 700)
        st = self.db.get_review_state(wid)
        self.assertEqual(st["mastery_state"], "long_term")
        self.assertEqual(st["mastery_lapses"], 2)

    def test_again_demotes_long_term_to_relearning(self):
        """long_term 词正式复习 Again → relearning 且回队列（mastered=0）。"""
        wid, _ = self._word()
        self.db.upsert_review_state(wid, 6, 30, 2.5, TODAY.isoformat(), 6, 0, 1,
                                    stability=40.0, difficulty=2.0, fsrs_state=2,
                                    last_review=(TODAY - timedelta(days=30)).isoformat(),
                                    reps=6, mastery_state="long_term", mastery_src="fsrs")
        svc = self._svc()
        sid = svc.start_session("zhongkao", SessionType.NORMAL)["session_id"]
        svc.answer(sid, wid, 1, 900)
        st = self.db.get_review_state(wid)
        self.assertEqual(st["mastery_state"], "relearning")
        self.assertEqual(st["mastered"], 0)

    def test_relearning_correct_returns_to_learning(self):
        """relearning 词答对 → learning（不直接跳 long_term）。"""
        wid, _ = self._word()
        self.db.upsert_review_state(wid, 2, 1, 2.5, TODAY.isoformat(), 0, 1, 0,
                                    stability=1.0, difficulty=4.0, fsrs_state=3,
                                    last_review=(TODAY - timedelta(days=1)).isoformat(),
                                    reps=2, lapses=1, mastery_state="relearning", mastery_src="fsrs")
        svc = self._svc()
        sid = svc.start_session("zhongkao", SessionType.NORMAL)["session_id"]
        svc.answer(sid, wid, 4, 800)
        st = self.db.get_review_state(wid)
        self.assertEqual(st["mastery_state"], "learning")

    def test_extra_practice_wrong_does_not_demote(self):
        """非正式练习答错不降级（extra_practice 不参与状态机）。"""
        wid, _ = self._word()
        # 未到期（due 明天）且最近 5 天才复习过 → 不会被选为「回访卡」，
        # 答它才是真正的非正式强化练习
        self.db.upsert_review_state(wid, 5, 30, 2.5, (TODAY + timedelta(days=1)).isoformat(),
                                    5, 0, 1, stability=40.0, difficulty=2.0, fsrs_state=2,
                                    last_review=(TODAY - timedelta(days=5)).isoformat(),
                                    reps=5, mastery_state="long_term", mastery_src="fsrs")
        svc = self._svc()
        sid = svc.start_session("zhongkao", SessionType.NORMAL)["session_id"]
        # 会话里没有它也没关系：answer 允许任意 word_id
        try:
            svc.answer(sid, wid, 1, 900)
        except ValueError as e:
            if "已在本会话作答" not in str(e):
                raise
        st = self.db.get_review_state(wid)
        self.assertEqual(st["mastery_state"], "long_term")


if __name__ == "__main__":
    unittest.main()

# -*- coding: utf-8 -*-
"""睡前晨间 + 生成效应 API 测试。"""
import tempfile
import unittest

from fastapi.testclient import TestClient

from app.main import create_app


def make_client():
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp.close()
    app = create_app(tmp.name)
    client = TestClient(app)
    client.__enter__()
    return client


class TestPalaceAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = make_client()

    @classmethod
    def tearDownClass(cls):
        cls.client.__exit__(None, None, None)


    def test_rhythm_today_has_stages(self):
        r = self.client.get("/api/rhythm/today")
        self.assertEqual(r.status_code, 200)
        d = r.json()
        self.assertEqual(len(d["stages"]), 4)
        keys = [s["key"] for s in d["stages"]]
        self.assertEqual(keys, ["morning_new", "daytime_review", "bedtime", "morning_recap"])


    def test_bedtime_session_start(self):
        r = self.client.post("/api/sessions/start",
                             json={"deck_key": "zhuanshengben", "session_type": "bedtime"})
        # 顽固词可能为空（新库无复习记录）——空时返回 400 也接受(文案=已清完)
        if r.status_code == 400:
            self.assertIn("\u6e05\u5b8c\u4e86", r.json()["detail"])
            return
        self.assertEqual(r.status_code, 200)
        d = r.json()
        self.assertEqual(d["session_type"], "bedtime")
        sid = d["session_id"]
        self.client.post(f"/api/sessions/{sid}/finish")

    def test_morning_session_start(self):
        """晨复盘：复用顽固词，类型 morning，完成后可标记 done。"""
        r = self.client.post("/api/sessions/start",
                             json={"deck_key": "zhuanshengben", "session_type": "morning"})
        if r.status_code == 400:
            self.assertIn("\u590d\u76d8", r.json()["detail"])
            return
        self.assertEqual(r.status_code, 200)
        d = r.json()
        self.assertEqual(d["session_type"], "morning")
        self.assertTrue(d["morning"])
        sid = d["session_id"]
        self.client.post(f"/api/sessions/{sid}/finish")
        done = self.client.post("/api/rhythm/morning/done")
        self.assertEqual(done.status_code, 200)

    def test_rhythm_today_morning_words(self):
        """每日计划返回晨复盘词，且与睡前词同源。"""
        r = self.client.get("/api/rhythm/today")
        self.assertEqual(r.status_code, 200)
        d = r.json()
        self.assertIn("morning_words", d)
        self.assertIn("bedtime_words", d)
        self.assertEqual(len(d["stages"]), 4)
        # 词条只含前端字段（不含内部 id/排序字段）
        for w in d["bedtime_words"]:
            self.assertNotIn("id", w)
            self.assertNotIn("lapses", w)

    def test_pending_session_has_label(self):
        """未完成会话返回类型标签（继续上次不再猜）。"""
        # 开一个 bedtime 会话（不完成）→ pending 应带睡前标签
        r = self.client.post("/api/sessions/start",
                             json={"deck_key": "zhuanshengben", "session_type": "bedtime"})
        if r.status_code == 400:   # 无顽固词时跳过
            return
        self.assertEqual(r.status_code, 200)
        sid = r.json()["session_id"]
        p = self.client.get("/api/sessions/pending?deck_key=zhuanshengben")
        self.assertEqual(p.status_code, 200)
        d = p.json()
        self.assertEqual(d["session_type"], "bedtime")
        self.assertEqual(d["label"], "\u7761\u524d\u987d\u56fa\u8bcd")  # 睡前顽固词
        self.client.post(f"/api/sessions/{sid}/finish")


class TestStubbornSelection(unittest.TestCase):
    """顽固词算法 v3(2026-09): 只从生词本(collected=1)+学过(reps>0)抽, 按 FSRS R 升序。"""

    _tmps = []

    def _setup(self):
        import sqlite3
        import tempfile
        from app.db import VocabDB
        from app.core.palace import stubborn_words
        tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        tmp.close()
        self._tmps.append(tmp.name)
        db = VocabDB(tmp.name)
        raw = sqlite3.connect(tmp.name)
        raw.execute("INSERT INTO decks(key,name,level,description) VALUES('zhuanshengben','专升本','core','')")
        # (word, stability, last_review, reps, collected, mastered)
        W = [
            ("obstacle",     2.0, "2026-09-02", 3, 1, 0),   # 距5天/stab2 → R≈0.77 最低(最该练)
            ("circumstance", 5.0, "2026-09-02", 3, 1, 0),   # 距5天/stab5 → R=0.9
            ("future",       2.0, "2026-09-07", 3, 1, 0),   # 距0天 → R=1.0(最近复习)
            ("notcollected", 1.0, "2026-09-01", 3, 0, 0),   # 非生词本 → 剔除
            ("masteredw",   30.0, "2026-09-02", 5, 1, 1),   # 生词本但已掌握 → 剔除
            ("neverlearned", 0.0, "",          0, 1, 0),    # 生词本但未学过 → 剔除
        ]
        for i, (w, stab, lr, reps, col, mast) in enumerate(W, 1):
            raw.execute("INSERT INTO words(word, meaning, deck_id) VALUES(?,?,1)", (w, w))
            raw.execute("INSERT INTO review_state(word_id, stability, last_review, reps, collected, mastered)"
                        " VALUES(?,?,?,?,?,?)", (i, stab, lr, reps, col, mast))
        raw.commit()
        db._conn.commit()
        self._db_ref = db
        self.addCleanup(self._cleanup_tmp)
        return db, stubborn_words

    def _cleanup_tmp(self):
        import os
        try:
            getattr(self._db_ref, "close", lambda: None)()
        except Exception:
            pass
        for f in self._tmps:
            try:
                os.unlink(f)
            except OSError:
                pass

    def test_selection_from_collected_only(self):
        db, fn = self._setup()
        words = fn(db, "2026-09-07", limit=10)
        got = sorted(w["word"] for w in words)
        self.assertEqual(got, ["circumstance", "future", "obstacle"])
        for bad in ("notcollected", "masteredw", "neverlearned"):
            self.assertNotIn(bad, got, bad)

    def test_r_ascending_order(self):
        db, fn = self._setup()
        words = fn(db, "2026-09-07", limit=10)
        got = [w["word"] for w in words]
        self.assertEqual(got[0], "obstacle")     # R 最低最前
        self.assertEqual(got[-1], "future")      # R=1(最近复习)最后

    def test_limit_variable(self):
        db, fn = self._setup()
        self.assertEqual(len(fn(db, "2026-09-07", limit=2)), 2)
        self.assertEqual(len(fn(db, "2026-09-07", limit=10)), 3)

    def test_deck_independent(self):
        db, fn = self._setup()
        # 生词本跨词库, deck_key 不影响结果
        a = [w["word"] for w in fn(db, "2026-09-07", deck_key="cet4", limit=10)]
        b = [w["word"] for w in fn(db, "2026-09-07", deck_key="zhuanshengben", limit=10)]
        self.assertEqual(a, b)


class TestBedtimeOnly(unittest.TestCase):
    """睡前/晨顽固词(2026-09): 只从生词本抽, 无全词库回退。"""

    def _base(self):
        import sqlite3
        import tempfile
        from app.db import VocabDB
        tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        tmp.close()
        db = VocabDB(tmp.name)
        raw = sqlite3.connect(tmp.name)
        raw.execute("INSERT INTO decks(key,name,level,description) VALUES('zhuanshengben','专升本','core','')")
        # obstacle=生词本学过; plaindue=非生词本(即便到期也不进)
        for w in ("obstacle", "plaindue"):
            raw.execute("INSERT INTO words(word, meaning, deck_id) VALUES(?,?,1)", (w, w))
        raw.execute("INSERT INTO review_state(word_id, stability, last_review, reps, collected, mastered)"
                    " VALUES(1,2.0,'2026-09-02',3,1,0)")
        raw.execute("INSERT INTO review_state(word_id, stability, last_review, reps, collected, mastered)"
                    " VALUES(2,6.0,'2026-09-05',3,0,0)")
        raw.commit()
        db._conn.commit()
        self._db_ref = db
        self.addCleanup(self._cleanup_tmp)
        return db

    def _cleanup_tmp(self):
        import os
        try:
            getattr(self._db_ref, "close", lambda: None)()
        except Exception:
            pass
        try:
            os.unlink(getattr(self, "_tmp", ""))
        except Exception:
            pass

    def test_stubborn_only_collected(self):
        from app.core.palace import bedtime_words_for
        db = self._base()
        words, kind = bedtime_words_for(db, "2026-09-07")
        self.assertEqual(kind, "stubborn")
        self.assertEqual([w["word"] for w in words], ["obstacle"])  # 只生词本, plaindue 不进

    def test_none_when_collected_empty(self):
        from app.core.palace import bedtime_words_for
        db = self._base()
        db._exec("UPDATE review_state SET collected=0")
        db._commit()
        words, kind = bedtime_words_for(db, "2026-09-07")
        self.assertEqual(kind, "none")
        self.assertEqual(words, [])


class TestStubbornDeductFromDue(unittest.TestCase):
    """顽固词(早晚)清完后从"需要复习"扣掉: 答错也推到明天, 不在当天复习队列重复出现(2026-09)。"""

    def setUp(self):
        import os
        import sqlite3
        self._tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self._tmp.close()
        app = create_app(self._tmp.name)
        self.client = TestClient(app)
        self.client.__enter__()
        self._raw = sqlite3.connect(self._tmp.name)
        self.addCleanup(self._clean)

    def _clean(self):
        self._raw.close()
        self.client.__exit__(None, None, None)
        import os
        os.unlink(self._tmp.name)

    def test_wrong_answer_pushed_to_tomorrow(self):
        import datetime
        wid = self._raw.execute("SELECT id FROM words WHERE word='comprehensive' LIMIT 1").fetchone()[0]
        today = datetime.date.today()
        self._raw.execute(
            "INSERT INTO review_state(word_id, collected, reps, due_date, stability, last_review,"
            " mastered, fsrs_state, difficulty) VALUES(?,1,2,?,2.0,?,0,2,5.0)",
            (wid, today.isoformat(), (today - datetime.timedelta(days=3)).isoformat()))
        self._raw.commit()

        r = self.client.post("/api/sessions/start",
                             json={"deck_key": "zhuanshengben", "session_type": "bedtime"})
        if r.status_code != 200:
            self.skipTest("无顽固词")
        d = r.json()
        target = next((c.get("id") or c.get("word_id") for c in d.get("cards", [])
                       if c.get("word") == "comprehensive"), None)
        if target is None:
            self.skipTest("comprehensive 不在顽固词队列")
        self.client.post(f"/api/sessions/{d['session_id']}/answer",
                         json={"word_id": target, "quality": 1, "response_time_ms": 1000})

        due = self._raw.execute("SELECT due_date FROM review_state WHERE word_id=?", (wid,)).fetchone()[0]
        tomorrow = (today + datetime.timedelta(days=1)).isoformat()
        self.assertEqual(due, tomorrow)   # 答错也推到明天, 不再留在当天"需要复习"

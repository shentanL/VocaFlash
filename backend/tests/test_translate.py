# -*- coding: utf-8 -*-
"""句子翻译(英译汉/汉译英)测试: 句库 / 出题 / 判定。"""
import os
import tempfile
import unittest

from fastapi.testclient import TestClient

from app.main import create_app
from app.core import translate


def make_client():
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp.close()
    app = create_app(tmp.name)
    client = TestClient(app)
    client.__enter__()
    return client


class TestTranslate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = make_client()

    @classmethod
    def tearDownClass(cls):
        cls.client.__exit__(None, None, None)

    def test_sentences_loaded(self):
        """合并句库(纯句 + 含固定搭配句)非空, 字段完整。"""
        sents = translate.load_sentences()
        self.assertGreater(len(sents), 100)
        for s in sents:
            self.assertTrue(s.get("en"))
            self.assertTrue(s.get("zh"))
            self.assertIsInstance(s.get("id"), int)

    def test_has_phrase_sentences(self):
        """句库含固定搭配句(用户要求, 短句固定搭配)。"""
        ph = [s for s in translate.load_sentences() if s.get("phrase")]
        self.assertGreater(len(ph), 50)

    def test_session_en2zh(self):
        r = self.client.get("/api/translate/session?mode=en2zh")
        self.assertEqual(r.status_code, 200)
        d = r.json()
        self.assertEqual(d["mode"], "en2zh")
        self.assertEqual(len(d["sentences"]), 5)
        ids = [s["id"] for s in d["sentences"]]
        self.assertEqual(len(ids), len(set(ids)))          # 不重复
        for s in d["sentences"]:
            self.assertTrue(s["prompt"])

    def test_session_zh2en(self):
        d = self.client.get("/api/translate/session?mode=zh2en").json()
        self.assertEqual(d["mode"], "zh2en")
        self.assertEqual(len(d["sentences"]), 5)

    def test_session_mixed_phrase(self):
        """出题交错: 5 句里至少含 1 句固定搭配句。"""
        d = self.client.get("/api/translate/session?mode=en2zh").json()
        ph = [s for s in d["sentences"] if s.get("phrase")]
        self.assertGreaterEqual(len(ph), 1, "前 5 句应含固定搭配")

    def test_check_empty_answer(self):
        r = self.client.post("/api/translate/check", json={"sid": 1, "mode": "en2zh", "answer": ""})
        self.assertEqual(r.status_code, 200)
        self.assertIn("error", r.json())

    def test_check_bad_sid(self):
        r = self.client.post("/api/translate/check", json={"sid": 99999999, "mode": "en2zh", "answer": "x"})
        self.assertEqual(r.status_code, 200)
        self.assertIn("error", r.json())

    def test_check_offline_fallback(self):
        """无 AI key → 降级为对照自评(不崩, 给参考译文)。"""
        old = os.environ.pop("DEEPSEEK_API_KEY", None)
        try:
            d = self.client.get("/api/translate/session?mode=en2zh").json()
            sid = d["sentences"][0]["id"]
            r = self.client.post("/api/translate/check",
                                 json={"sid": sid, "mode": "en2zh", "answer": "测试译文"})
            self.assertEqual(r.status_code, 200)
            j = r.json()
            self.assertTrue(j.get("reference"))
            self.assertEqual(j.get("source"), "offline")
        finally:
            if old is not None:
                os.environ["DEEPSEEK_API_KEY"] = old

    def test_stats(self):
        r = self.client.get("/api/translate/stats")
        self.assertEqual(r.status_code, 200)
        self.assertIn("total", r.json())

    def test_mistakes_endpoint(self):
        r = self.client.get("/api/translate/mistakes")
        self.assertEqual(r.status_code, 200)
        self.assertIn("count", r.json())
        self.assertIn("items", r.json())

    def test_schedule_wrong_then_promote(self):
        """翻错入错题本 → 重练翻对逐级升级 → 到顶移出(掌握)。"""
        import datetime
        from app.core import translate
        db = self.client.app.state.db
        translate._schedule(db, 1, "en2zh", {"verdict": "wrong", "cause": "时态"}, "x",
                            today=datetime.date(2026, 10, 1))
        m = db.translate_get(1)
        self.assertEqual(m["step"], 0)
        self.assertEqual(m["cause"], "时态")
        self.assertTrue(m["due_date"])
        # 重练翻对 → 升一级
        translate._schedule(db, 1, "en2zh", {"verdict": "correct"}, "y",
                            today=datetime.date(2026, 10, 2))
        self.assertEqual(db.translate_get(1)["step"], 1)
        # 继续翻对到掌握
        for _ in range(3):
            translate._schedule(db, 1, "en2zh", {"verdict": "correct"}, "y",
                                today=datetime.date(2026, 11, 1))
        m = db.translate_get(1)
        self.assertGreaterEqual(m["step"], 4)
        self.assertIsNone(m["due_date"])

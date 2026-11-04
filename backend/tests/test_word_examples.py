# -*- coding: utf-8 -*-
"""多例句真实语境库 + 错词重练测试：数据完整性 + REST API。"""
import json
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import create_app

DATA = Path(__file__).resolve().parent.parent / "app" / "data" / "word_examples.json"


def make_client():
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp.close()
    app = create_app(tmp.name)
    client = TestClient(app)
    client.__enter__()
    return client


class TestWordExamplesData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(DATA.read_text(encoding="utf-8"))

    def test_large_coverage(self):
        self.assertGreaterEqual(len(self.data), 2000, "多例句库应覆盖 2000+ 词")

    def test_entry_shape(self):
        for word, exs in list(self.data.items())[:50]:
            self.assertGreaterEqual(len(exs), 2, f"{word} 至少 2 条例句")
            for e in exs:
                self.assertTrue(e["en"])
                self.assertIn("src", e)


class TestStudyApi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = make_client()

    def test_session_cards_have_examples(self):
        d = self.client.post("/api/sessions/start",
                             json={"deck_key": "zhuanshengben", "session_type": "normal"}).json()
        for card in d["cards"]:
            self.assertGreaterEqual(len(card["examples"]), 1)
            self.assertEqual(card["examples"][0]["en"], card["example"])

    def test_weak_session_endpoint(self):
        d = self.client.post("/api/sessions/start",
                             json={"deck_key": "zhuanshengben", "session_type": "normal"}).json()
        ids = [c["word_id"] for c in d["cards"]][:3]
        r = self.client.post("/api/sessions/weak", json={"word_ids": ids})
        self.assertEqual(r.status_code, 200)
        w = r.json()
        self.assertTrue(w["weak_retry"])
        self.assertEqual([c["word_id"] for c in w["cards"]], ids)

    def test_weak_session_empty_400(self):
        r = self.client.post("/api/sessions/weak", json={"word_ids": []})
        self.assertEqual(r.status_code, 400)

    def test_vocab_detail_has_examples(self):
        d = self.client.get("/api/vocab/detail?word=achieve").json()
        self.assertGreaterEqual(len(d["examples"]), 2)
        self.assertEqual(d["examples"][0]["src"], "词典")


if __name__ == "__main__":
    unittest.main()

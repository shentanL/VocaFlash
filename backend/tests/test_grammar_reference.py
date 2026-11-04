# -*- coding: utf-8 -*-
"""语法速查（Grammar Reference）与每日一点测试：数据完整性 + REST API。"""
import json
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import create_app

DATA = Path(__file__).resolve().parent.parent / "app" / "data" / "grammar_reference.json"


def make_client():
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp.close()
    app = create_app(tmp.name)
    client = TestClient(app)
    client.__enter__()
    return client


class TestReferenceData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(DATA.read_text(encoding="utf-8"))

    def test_has_items_and_topics(self):
        self.assertGreaterEqual(len(self.data["items"]), 30, "速查条目应不少于 30 条")
        self.assertGreaterEqual(len(self.data["topics"]), 8)

    def test_item_structure(self):
        for it in self.data["items"]:
            self.assertIn("id", it)
            self.assertIn("topic", it)
            self.assertIn("title", it)
            self.assertIn("rule", it)
            self.assertIn("formula", it)
            self.assertTrue(it["examples"], f"条目 {it['id']} 缺例句")
            for e in it["examples"]:
                self.assertTrue(e["en"])
                self.assertTrue(e["cn"])
            m = it.get("mistake") or {}
            self.assertTrue(m.get("wrong") and m.get("right") and m.get("why"),
                            f"条目 {it['id']} 缺常见错误对照")

    def test_ids_unique(self):
        ids = [it["id"] for it in self.data["items"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(sorted(ids), list(range(1, len(ids) + 1)))


class TestReferenceApi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = make_client()

    def test_reference_endpoint(self):
        d = self.client.get("/api/grammar/reference").json()
        self.assertGreaterEqual(len(d["items"]), 30)
        self.assertIn("topics", d)

    def test_daily_endpoint_deterministic(self):
        d1 = self.client.get("/api/grammar/reference/daily").json()
        d2 = self.client.get("/api/grammar/reference/daily").json()
        self.assertIsNotNone(d1["item"])
        self.assertEqual(d1["item"]["id"], d2["item"]["id"])
        self.assertEqual(d1["date"], d2["date"])

    def test_daily_item_shape(self):
        d = self.client.get("/api/grammar/reference/daily").json()
        it = d["item"]
        self.assertIn("title", it)
        self.assertIn("examples", it)
        self.assertTrue(it["examples"])


if __name__ == "__main__":
    unittest.main()

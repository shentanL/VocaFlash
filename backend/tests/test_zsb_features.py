# -*- coding: utf-8 -*-
"""浙江专升本专题库 API 测试：熟词僻义 / 高频词组 / 词库分层。"""
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import create_app


def make_client():
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp.close()
    app = create_app(tmp.name)
    client = TestClient(app)
    client.__enter__()
    client._db_path = tmp.name
    return client


class TestZsbFeatures(unittest.TestCase):
    def setUp(self):
        self.client = make_client()
        self.addCleanup(self._cleanup)

    def _cleanup(self):
        self.client.__exit__(None, None, None)
        self.client.close()
        try:
            Path(self.client._db_path).unlink()
        except OSError:
            pass

    def test_polysemy_list_and_search(self):
        r = self.client.get("/api/zsb/polysemy?limit=5")
        self.assertEqual(r.status_code, 200)
        d = r.json()
        self.assertEqual(d["kind"], "polysemy")
        self.assertGreaterEqual(d["total"], 150)
        self.assertLessEqual(len(d["items"]), 5)
        first = d["items"][0]
        for key in ("word", "common", "uncommon", "example", "example_cn"):
            self.assertIn(key, first)

        r = self.client.get("/api/zsb/polysemy?q=spring")
        d = r.json()
        self.assertGreaterEqual(d["total"], 1)
        self.assertTrue(any("spring" in it["word"] for it in d["items"]))

    def test_phrases_list_and_search(self):
        r = self.client.get("/api/zsb/phrases?limit=5")
        self.assertEqual(r.status_code, 200)
        d = r.json()
        self.assertEqual(d["kind"], "phrases")
        self.assertGreaterEqual(d["total"], 300)
        self.assertIn("phrase", d["items"][0])

        r = self.client.get("/api/zsb/phrases?q=break")
        d = r.json()
        self.assertGreaterEqual(d["total"], 5)
        self.assertTrue(any("break" in it["phrase"] for it in d["items"]))

    def test_phrases_category_filter(self):
        """高频词组按统一分类筛选（动词短语/介词短语/形容词副词短语/固定句式/数量短语）。"""
        import json
        from pathlib import Path
        data = json.loads(Path("app/data/zsb_phrases.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(data), 600)
        cats = {x.get("cat") for x in data}
        self.assertIn("动词短语", cats)
        self.assertIn("介词短语", cats)
        self.assertIn("形容词/副词短语", cats)
        # 接口按分类过滤
        r = self.client.get("/api/zsb/phrases?limit=50&cat=介词短语")
        self.assertEqual(r.status_code, 200)
        d = r.json()
        self.assertGreaterEqual(d["total"], 50)
        self.assertTrue(all(it.get("cat") == "介词短语" for it in d["items"]))
        # 全部条目都有分类
        self.assertTrue(all(x.get("cat") for x in data))

    def test_words_tier_filter_and_order(self):
        r = self.client.get("/api/words/zhuanshengben?limit=8&sort=tier")
        self.assertEqual(r.status_code, 200)
        d = r.json()
        self.assertEqual(d["total"], d["tier_counts"]["all"])
        self.assertGreater(d["tier_counts"]["core"], 1000)
        self.assertEqual(d["tier_counts"]["basic"], 2269)   # 2026-09 解锁: 基础词全显示(补 46 考纲词后 2223→2269)
        self.assertEqual(d["tier_counts"]["advanced"], 461)  # 2026-10 补 46 真题词后 415→461
        self.assertEqual(d["words"][0]["tier_key"], "core")

        r = self.client.get("/api/words/zhuanshengben?tier=advanced&limit=3")
        d = r.json()
        self.assertGreater(d["total"], 0)   # 提高层已解锁

        r = self.client.get("/api/words/zhuanshengben?tier=bad")
        self.assertEqual(r.status_code, 400)

# -*- coding: utf-8 -*-
"""「从46到146」学习路径 API 测试：阶段配置 / 诊断定位。"""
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


class TestPathApi(unittest.TestCase):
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

    def test_stages(self):
        r = self.client.get("/api/path/stages")
        self.assertEqual(r.status_code, 200)
        d = r.json()
        self.assertEqual(len(d["stages"]), 8)
        self.assertEqual(d["total_score"], 150)
        # 阶段分数区间递增且衔接
        prev = 46
        for s in d["stages"]:
            self.assertGreaterEqual(s["score_from"], prev)
            self.assertGreater(s["score_to"], s["score_from"])
            prev = s["score_from"]

    def test_diagnostic_and_result(self):
        r = self.client.get("/api/path/diagnostic")
        self.assertEqual(r.status_code, 200)
        qs = r.json()["questions"]
        self.assertEqual(len(qs), 10)
        for q in qs:
            self.assertEqual(len(q["options"]), 4)

        # 全对 -> 高分起点；全错 -> 最低起点
        good = {"1": "A", "2": "C", "3": "C", "4": "B", "5": "C",
                "6": "B", "7": "C", "8": "B", "9": "B", "10": "C"}
        r2 = self.client.post("/api/path/diagnostic/result", json={"answers": good})
        self.assertEqual(r2.status_code, 200)
        d = r2.json()
        self.assertEqual(d["correct"], 10)
        self.assertGreaterEqual(d["stage"]["score_from"], 110)

        r3 = self.client.post("/api/path/diagnostic/result", json={"answers": {}})
        d3 = r3.json()
        self.assertEqual(d3["correct"], 0)
        self.assertEqual(d3["stage"]["score_from"], 46)


class TestStageMapping(unittest.TestCase):
    """诊断分级必须单调递增、不跳阶段：每个分数档都落到一个阶段。"""

    def test_mapping_monotonic_no_skip(self):
        from app.routers.path import _stage_for_score
        ids = [_stage_for_score(c)["id"] for c in range(11)]  # 0..10 分
        # 单调不减
        self.assertEqual(ids, sorted(ids), f"分级不单调: {ids}")
        # 相邻分差不超过 1（不允许跳过阶段）
        for a, b in zip(ids, ids[1:]):
            self.assertLessEqual(b - a, 1, f"跳过阶段: {a} -> {b}")
        # 覆盖到第 7 阶段（满分能分到 L7 翻译+写作）
        self.assertGreaterEqual(ids[-1], 7)
        # 覆盖第 4 阶段（词组弹药必须可达）
        self.assertIn(4, ids)


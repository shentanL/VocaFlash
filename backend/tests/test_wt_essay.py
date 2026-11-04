# -*- coding: utf-8 -*-
"""写作翻译增强测试：AI 作文批改（本地兜底）。"""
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
    return client


class TestWtEssay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = make_client()

    def test_essay_review_local_fallback(self):
        r = self.client.post("/api/ai/essay/review", json={
            "essay": "I like english. It is very interesting. I study english every day.",
            "prompt": "My English Study"})
        self.assertEqual(r.status_code, 200)
        d = r.json()
        # 配置了 DEEPSEEK_API_KEY 时走 AI 阅卷，否则本地自查；两者都算可用
        self.assertIn(d["source"], ("ai", "local", "cache"))
        self.assertIn("review", d)

    def test_essay_review_empty_400(self):
        r = self.client.post("/api/ai/essay/review", json={"essay": ""})
        self.assertEqual(r.status_code, 400)


if __name__ == "__main__":
    unittest.main()

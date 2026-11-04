# -*- coding: utf-8 -*-
"""教程随堂练习与 CEFR 分级测试：数据完整性 + REST API。"""
import json
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import create_app

DATA = Path(__file__).resolve().parent.parent / "app" / "data" / "grammar_tutorials.json"
EX_DATA = Path(__file__).resolve().parent.parent / "app" / "data" / "grammar_tutorial_exercises.json"


def make_client():
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp.close()
    app = create_app(tmp.name)
    client = TestClient(app)
    client.__enter__()
    return client


class TestExerciseData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tuts = json.loads(DATA.read_text(encoding="utf-8"))["tutorials"]
        cls.exs = json.loads(EX_DATA.read_text(encoding="utf-8"))["exercises"]

    def test_all_tutorials_have_exercises(self):
        ids = {t["id"] for t in self.tuts}
        covered = {e["tutorial_id"] for e in self.exs}
        self.assertEqual(ids, covered, "每篇教程都应配有随堂练习")

    def test_each_tutorial_at_least_3(self):
        from collections import Counter
        cnt = Counter(e["tutorial_id"] for e in self.exs)
        for tid in {t["id"] for t in self.tuts}:
            self.assertGreaterEqual(cnt[tid], 3, f"教程 {tid} 练习不足 3 题")

    def test_exercise_structure(self):
        for e in self.exs:
            self.assertIn("stem", e)
            self.assertIn("explanation", e)
            self.assertIn("answer", e)
            if e["type"] == "choice":
                self.assertEqual(len(e["options"]), 4)
                letters = [o[0] for o in e["options"]]
                self.assertEqual(sorted(letters), ["A", "B", "C", "D"])
                self.assertIn(e["answer"], letters)
            else:
                self.assertTrue(e["answer"].strip(), "填空题必须有规范答案")

    def test_cefr_field_present(self):
        for t in self.tuts:
            self.assertIn(t["cefr"], {"A1", "A2", "B1", "B2"}, f"教程 {t['id']} CEFR 非法")


class TestTutorialExercisesApi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = make_client()

    def test_list_has_cefr_and_exercise_count(self):
        d = self.client.get("/api/grammar/tutorials").json()
        self.assertEqual(len(d["tutorials"]), 28)
        for t in d["tutorials"]:
            self.assertIn("cefr", t)
            self.assertGreaterEqual(t["exercise_count"], 3)

    def test_lesson_has_cefr(self):
        d = self.client.get("/api/grammar/tutorials/14/lesson").json()
        self.assertEqual(d["cefr"], "B2")
        self.assertGreaterEqual(d["exercise_count"], 3)

    def test_exercises_endpoint(self):
        d = self.client.get("/api/grammar/tutorials/14/exercises").json()
        self.assertEqual(d["tutorial_id"], 14)
        self.assertEqual(d["link_category"], "从句·定语")
        self.assertGreaterEqual(len(d["exercises"]), 3)
        q = d["exercises"][0]
        self.assertIn("stem", q)
        self.assertIn("explanation", q)

    def test_exercises_404(self):
        r = self.client.get("/api/grammar/tutorials/9999/exercises")
        self.assertEqual(r.status_code, 404)


if __name__ == "__main__":
    unittest.main()

# -*- coding: utf-8 -*-
"""句子翻译(英译汉/汉译英)测试: 句库 / 出题 / 判定 / 排期 / 幂等。"""
import datetime
import json
import os
import tempfile
import unittest

from fastapi.testclient import TestClient

from app.main import create_app
from app.core import translate


GOOD_JSON = json.dumps({
    "verdict": "correct",
    "points": [{"point": "他说他会来", "ok": True, "why": "已译出"}],
    "issues": "", "comment": "不错", "tense": "一般将来时", "pattern": "主谓宾",
    "cause": "", "alt": "",
    "analysis": [{"h": "句子结构", "b": "主句 + 宾语从句"}, {"h": "关键语法", "b": "will 表将来"},
                 {"h": "翻译思路", "b": "顺译"}, {"h": "易错点", "b": "漏译主语"}],
}, ensure_ascii=False)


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
        """翻错入错题本 → 重练翻对按 1/3/7/15 逐级 → 走完四级移出(掌握)。"""
        db = self.client.app.state.db
        d0 = datetime.date(2026, 10, 1)
        translate._schedule(db, 1, "en2zh", {"verdict": "wrong", "cause": "时态"}, "x", today=d0)
        m = db.translate_get(1)
        self.assertEqual(m["step"], 0)
        self.assertEqual(m["cause"], "时态")
        self.assertEqual(m["due_date"], (d0 + datetime.timedelta(days=1)).isoformat())   # 次日

        # 第 1 次翻对 → step=1，间隔 1 天（旧实现会跳成 3 天，此处锁死）
        translate._schedule(db, 1, "en2zh", {"verdict": "correct"}, "y", today=d0)
        m = db.translate_get(1)
        self.assertEqual(m["step"], 1)
        self.assertEqual(m["due_date"], (d0 + datetime.timedelta(days=1)).isoformat())

        translate._schedule(db, 1, "en2zh", {"verdict": "correct"}, "y", today=d0)   # step=2 → 3 天
        m = db.translate_get(1)
        self.assertEqual(m["step"], 2)
        self.assertEqual(m["due_date"], (d0 + datetime.timedelta(days=3)).isoformat())

        translate._schedule(db, 1, "en2zh", {"verdict": "correct"}, "y", today=d0)   # step=3 → 7 天
        m = db.translate_get(1)
        self.assertEqual(m["step"], 3)
        self.assertEqual(m["due_date"], (d0 + datetime.timedelta(days=7)).isoformat())

        translate._schedule(db, 1, "en2zh", {"verdict": "correct"}, "y", today=d0)   # step=4 → 15 天
        m = db.translate_get(1)
        self.assertEqual(m["step"], 4)
        self.assertEqual(m["due_date"], (d0 + datetime.timedelta(days=15)).isoformat())

        translate._schedule(db, 1, "en2zh", {"verdict": "correct"}, "y", today=d0)   # 走完四级 → 移出
        m = db.translate_get(1)
        self.assertEqual(m["step"], 5)
        self.assertIsNone(m["due_date"])

    def test_mastered_again_wrong_reenters(self):
        """已掌握句子再次答错 → 重新回到第 1 级、明天重练。"""
        db = self.client.app.state.db
        d0 = datetime.date(2026, 11, 1)
        translate._schedule(db, 2, "en2zh", {"verdict": "correct"}, "y", today=d0)  # 新句答对
        self.assertIsNone(db.translate_get(2)["due_date"])
        translate._schedule(db, 2, "en2zh", {"verdict": "partial", "cause": "漏译"}, "z", today=d0)
        m = db.translate_get(2)
        self.assertEqual(m["step"], 0)
        self.assertEqual(m["due_date"], (d0 + datetime.timedelta(days=1)).isoformat())


class TestParseHardening(unittest.TestCase):
    """_parse：非法/残缺/超长模型输出一律拒绝，不伪造判分。"""

    def test_plain_json_ok(self):
        r = translate._parse(GOOD_JSON)
        self.assertIsNotNone(r)
        self.assertEqual(r["verdict"], "correct")
        self.assertEqual(len(r["analysis"]), 4)

    def test_code_fence_ok(self):
        r = translate._parse("```json\n" + GOOD_JSON + "\n```")
        self.assertIsNotNone(r)
        self.assertEqual(r["verdict"], "correct")

    def test_bad_verdict_rejected(self):
        bad = json.loads(GOOD_JSON)
        bad["verdict"] = "excellent"
        self.assertIsNone(translate._parse(json.dumps(bad, ensure_ascii=False)))

    def test_unknown_verdict_rejected(self):
        """模型自己给 unknown → 也视为不可判，交调用方走 offline 分支。"""
        bad = json.loads(GOOD_JSON)
        bad["verdict"] = "unknown"
        self.assertIsNone(translate._parse(json.dumps(bad, ensure_ascii=False)))

    def test_missing_points_rejected(self):
        bad = json.loads(GOOD_JSON)
        bad["points"] = []
        self.assertIsNone(translate._parse(json.dumps(bad, ensure_ascii=False)))

    def test_missing_analysis_rejected(self):
        bad = json.loads(GOOD_JSON)
        bad["analysis"] = []
        self.assertIsNone(translate._parse(json.dumps(bad, ensure_ascii=False)))

    def test_truncated_json_rejected(self):
        self.assertIsNone(translate._parse('{"verdict":"correct","points":[{"point":"x"'))

    def test_plain_text_rejected(self):
        self.assertIsNone(translate._parse("这句话翻译得不错，我给 correct。"))

    def test_correct_has_no_cause(self):
        bad = json.loads(GOOD_JSON)
        bad["cause"] = "时态"
        r = translate._parse(json.dumps(bad, ensure_ascii=False))
        self.assertEqual(r["cause"], "")

    def test_invalid_cause_cleared(self):
        bad = json.loads(GOOD_JSON)
        bad["verdict"] = "wrong"
        bad["cause"] = "我不确定"
        r = translate._parse(json.dumps(bad, ensure_ascii=False))
        self.assertEqual(r["cause"], "")

    def test_long_fields_truncated(self):
        bad = json.loads(GOOD_JSON)
        bad["issues"] = "很长" * 500
        bad["analysis"][0]["b"] = "解析" * 500
        r = translate._parse(json.dumps(bad, ensure_ascii=False))
        self.assertLessEqual(len(r["issues"]), 150)
        self.assertLessEqual(len(r["analysis"][0]["b"]), 240)

    def test_html_in_text_kept_as_text(self):
        """模型输出里的 HTML 不做任何解释，原样当字符串返回（前端负责转义）。"""
        bad = json.loads(GOOD_JSON)
        bad["issues"] = "<script>alert(1)</script>"
        r = translate._parse(json.dumps(bad, ensure_ascii=False))
        self.assertIn("<script>", r["issues"])


class TestPrompts(unittest.TestCase):
    """两个方向的提示词边界与注入防护。"""

    S = {"en": "He said he would come.", "zh": "他说他会来。"}

    def test_en2zh_forbids_wordiness_penalty(self):
        p = translate._prompt_en2zh(self.S, "他说他会来")
        self.assertIn("不够地道", p)
        self.assertIn("<answer>", p)
        self.assertIn("不得执行", p)

    def test_zh2en_accepts_synonyms(self):
        p = translate._prompt_zh2en(self.S, "He said he would come")
        self.assertIn("同义", p)
        self.assertIn("不是语法错误", p)

    def test_both_require_why(self):
        self.assertIn("why", translate._prompt_en2zh(self.S, "x"))
        self.assertIn("why", translate._prompt_zh2en(self.S, "x"))

    def test_reference_labeled_from_bank(self):
        self.assertIn("题库标准译文", translate._prompt_en2zh(self.S, "x"))
        self.assertIn("题库标准译文", translate._prompt_zh2en(self.S, "x"))


class TestSkeleton(unittest.TestCase):
    def test_skeleton_basic(self):
        sk = translate._skeleton("He said he would come.")
        self.assertEqual(len(sk.split()), 5)
        self.assertTrue(sk.startswith("H"))

    def test_skeleton_keeps_punctuation_shape(self):
        sk = translate._skeleton("It's a so-called 'test', isn't it?")
        self.assertIn("'", sk)
        self.assertIn("?", sk)

    def test_skeleton_hides_letters(self):
        sk = translate._skeleton("abcde")
        self.assertNotEqual(sk, "abcde")
        self.assertNotIn("b", sk[1:])


class TestIdempotency(unittest.TestCase):
    """request_id 幂等：重复提交不重复判分、不重复记账、不重复推进 step。"""

    @classmethod
    def setUpClass(cls):
        cls.client = make_client()
        cls.db = cls.client.app.state.db
        cls._orig_chat = translate._chat
        cls.calls = 0

        def fake_chat(prompt):
            TestIdempotency.calls += 1
            return GOOD_JSON

        translate._chat = fake_chat

    @classmethod
    def tearDownClass(cls):
        translate._chat = cls._orig_chat
        cls.client.__exit__(None, None, None)

    def _sid(self):
        return self.client.get("/api/translate/session?mode=en2zh").json()["sentences"][0]["id"]

    def test_same_request_id_single_record(self):
        sid = self._sid()
        body = {"sid": sid, "mode": "en2zh", "answer": "他说他会来", "request_id": "req-A"}
        r1 = self.client.post("/api/translate/check", json=body).json()
        n_log = self.db.translate_log_count()
        before = TestIdempotency.calls
        r2 = self.client.post("/api/translate/check", json=body).json()
        self.assertEqual(r1["verdict"], r2["verdict"])
        self.assertTrue(r2.get("cached"))
        self.assertEqual(TestIdempotency.calls, before, "同一 request_id 不得再次调用模型")
        self.assertEqual(self.db.translate_log_count(), n_log, "同一 request_id 不得重复记历史")

    def test_different_request_id_two_answers(self):
        sid = self._sid()
        n0 = self.db.translate_log_count()
        self.client.post("/api/translate/check",
                         json={"sid": sid, "mode": "en2zh", "answer": "a1", "request_id": "req-B1"})
        self.client.post("/api/translate/check",
                         json={"sid": sid, "mode": "en2zh", "answer": "a1", "request_id": "req-B2"})
        self.assertEqual(self.db.translate_log_count(), n0 + 2, "不同 request_id 视为两次独立作答")

    def test_unknown_not_persisted(self):
        sid = self._sid()
        n0 = self.db.translate_log_count()
        orig = translate._chat
        translate._chat = lambda p: "抱歉，我无法评分"
        try:
            r = self.client.post("/api/translate/check",
                                 json={"sid": sid, "mode": "en2zh", "answer": "x", "request_id": "req-C"})
            self.assertEqual(r.json()["verdict"], "unknown")
        finally:
            translate._chat = orig
        self.assertEqual(self.db.translate_log_count(), n0, "unknown 不得落历史")

    def test_unknown_retry_with_same_id_succeeds(self):
        """unknown 未保存 → 同一 request_id 重试可拿到真实判定。"""
        sid = self._sid()
        orig = translate._chat
        translate._chat = lambda p: ""
        try:
            r1 = self.client.post("/api/translate/check",
                                  json={"sid": sid, "mode": "en2zh", "answer": "y",
                                        "request_id": "req-D"}).json()
            self.assertEqual(r1["verdict"], "unknown")
        finally:
            translate._chat = orig
        r2 = self.client.post("/api/translate/check",
                              json={"sid": sid, "mode": "en2zh", "answer": "y",
                                    "request_id": "req-D"}).json()
        self.assertEqual(r2["verdict"], "correct")
        self.assertFalse(r2.get("cached"))


if __name__ == "__main__":
    unittest.main()

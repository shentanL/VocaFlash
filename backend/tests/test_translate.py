# -*- coding: utf-8 -*-
"""句子翻译(英译汉/汉译英)测试: 句库 / 出题 / 判定 / 排期 / 幂等。"""
import datetime
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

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
            self.assertTrue(s.get("notes"), "每题都应映射到 Obsidian 语法笔记")

    def test_grammar_notes_mapping(self):
        """句子翻译考点 → Obsidian 笔记文件名（供卡片标签/直链使用）。"""
        sents = translate.load_sentences()
        it_obj = next(s for s in sents
                      if "it 作形式宾语" in (s.get("point") or ""))
        notes = it_obj["notes"]
        self.assertNotIn("06-简单句构成", notes, "简单句不再默认挂泛泛的 06")
        self.assertIn("04-代词", notes)
        self.assertIn("19-非谓语动词", notes)
        passive = next(s for s in sents
                       if (s.get("point") or "") == "be+过去分词")
        self.assertIn("07-被动语态", passive["notes"])
        self.assertIn("01-过去式和过去分词的区别", passive["notes"])
        inverted = next(s for s in sents
                        if (s.get("tense") or "") == "倒装强调句")
        self.assertIn("13-倒装句", inverted["notes"])
        self.assertIn("20-强调句与省略", inverted["notes"])
        # 每个笔记目标都带具体知识点标题（可跳转到 file#Heading）
        for s in sents[:50]:
            for t in s.get("note_targets") or []:
                self.assertTrue(t.get("file"))
                self.assertTrue(t.get("heading"), f"缺少标题: {t}")
        it_targets = {t["file"]: t["heading"] for t in it_obj["note_targets"]}
        self.assertEqual(it_targets["19-非谓语动词"], "三、作宾语")
        self.assertEqual(it_targets["04-代词"], "4. 形式主语和形式宾语")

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
            self.assertTrue(s.get("notes"))
            self.assertTrue(s.get("note_targets"))
            self.assertTrue(all(t.get("heading") for t in s["note_targets"]))
            self.assertTrue(s.get("grammar") and s.get("point"))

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
        d = r.json()
        self.assertIn("total", d)
        self.assertGreater(d.get("sentences_loaded", 0), 100)
        self.assertEqual(len(d.get("sentence_files") or []), 3)
        self.assertEqual(d.get("sentence_load_errors"), 0)

    def test_mistakes_endpoint(self):
        r = self.client.get("/api/translate/mistakes")
        self.assertEqual(r.status_code, 200)
        self.assertIn("count", r.json())
        self.assertIn("items", r.json())

    def test_mistake_includes_previous_ai_analysis(self):
        """错题本条目要带最近一次 AI 解析，供前端点击查看。"""
        db = self.client.app.state.db
        sid = translate.load_sentences()[-1]["id"]
        ans = "我的错译"
        db.translate_log_add(sid, "zh2en", ans, "wrong", "时态", "2026-10-01T09:00:00",
                             analysis=json.dumps([{"h": "句子结构", "b": "先找主干"}], ensure_ascii=False),
                             tense="一般过去时", pattern="主谓宾", comment="注意时态")
        translate._schedule(db, sid, "zh2en", {"verdict": "wrong", "cause": "时态"}, ans,
                            today=datetime.date(2026, 10, 1))
        d = self.client.get("/api/translate/mistakes").json()
        item = next(x for x in d["items"] if x["sid"] == sid and x["mode"] == "zh2en")
        self.assertGreater(item.get("log_id") or 0, 0)
        self.assertEqual(item.get("analysis")[0]["h"], "句子结构")
        self.assertEqual(item.get("tense"), "一般过去时")
        self.assertEqual(item.get("comment"), "注意时态")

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

    def test_all_points_ok_cannot_be_wrong(self):
        """prompt 规则：所有要点 ok=true 时不得判 wrong → 整份输出作废。"""
        bad = json.loads(GOOD_JSON)
        bad["verdict"] = "wrong"
        bad["cause"] = "用词"
        self.assertIsNone(translate._parse(json.dumps(bad, ensure_ascii=False)))

    def test_two_failed_points_cannot_be_partial(self):
        """prompt 规则：2 个及以上要点 ok=false 时不得判 partial → 整份输出作废。"""
        bad = json.loads(GOOD_JSON)
        bad["verdict"] = "partial"
        bad["cause"] = "漏译"
        bad["points"] = [{"point": "要点一", "ok": False, "why": "漏"},
                         {"point": "要点二", "ok": False, "why": "错"}]
        self.assertIsNone(translate._parse(json.dumps(bad, ensure_ascii=False)))

    def test_one_failed_point_partial_allowed(self):
        """恰好一个要点失败时 partial 合法，保留判定。"""
        ok = json.loads(GOOD_JSON)
        ok["verdict"] = "partial"
        ok["cause"] = "漏译"
        ok["points"] = [{"point": "要点一", "ok": True, "why": "已译"},
                        {"point": "要点二", "ok": False, "why": "漏"}]
        r = translate._parse(json.dumps(ok, ensure_ascii=False))
        self.assertIsNotNone(r)
        self.assertEqual(r["verdict"], "partial")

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
        # wrong 必须至少有一个失败要点（否则违反 prompt 一致性规则，整份输出会被拒绝）
        bad["points"] = [{"point": "他说他会来", "ok": False, "why": "漏译"}]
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


class TestGradingWithStubChat(unittest.TestCase):
    """真实判分链路（stub 掉 _chat）：好/坏模型输出、一致性规则、重复提交幂等。"""

    def setUp(self):
        self.client = make_client()
        self.db = self.client.app.state.db
        self._orig_chat = translate._chat

    def tearDown(self):
        translate._chat = self._orig_chat
        self.client.__exit__(None, None, None)

    def _sid(self):
        return self.client.get("/api/translate/session?mode=en2zh").json()["sentences"][0]["id"]

    def _check(self, sid, output, req):
        translate._chat = lambda prompt: output
        return self.client.post("/api/translate/check",
                                json={"sid": sid, "mode": "en2zh", "answer": "测试译文",
                                      "request_id": req}).json()

    def test_good_output_is_persisted(self):
        sid = self._sid()
        n0 = self.db.translate_log_count()
        r = self._check(sid, GOOD_JSON, "stub-good")
        self.assertEqual(r["verdict"], "correct")
        self.assertTrue(r["points"])
        self.assertEqual(self.db.translate_log_count(), n0 + 1)

    def test_bad_model_output_is_unknown_and_not_persisted(self):
        sid = self._sid()
        n0 = self.db.translate_log_count()
        r = self._check(sid, "我觉得翻译得不错，但不给 JSON。", "stub-bad")
        self.assertEqual(r["verdict"], "unknown")
        self.assertEqual(r["source"], "offline")
        self.assertEqual(self.db.translate_log_count(), n0, "不可判输出不得落历史/排期")

    def test_unparsable_output_retries_once_and_recovers(self):
        """偶发坏 JSON 重试一次即可恢复，不直接判 unknown。"""
        sid = self._sid()
        calls = {"n": 0}

        def fake(prompt, max_tokens=1200):
            calls["n"] += 1
            return "不是 JSON" if calls["n"] == 1 else GOOD_JSON

        translate._chat = fake
        r = self.client.post("/api/translate/check",
                             json={"sid": sid, "mode": "en2zh", "answer": "测试译文",
                                   "request_id": "stub-retry-parse"}).json()
        self.assertEqual(r["verdict"], "correct")
        self.assertEqual(calls["n"], 2)

    def test_all_ok_but_wrong_is_unknown_and_not_persisted(self):
        sid = self._sid()
        n0 = self.db.translate_log_count()
        bad = json.loads(GOOD_JSON)
        bad["verdict"] = "wrong"
        bad["cause"] = "用词"
        r = self._check(sid, json.dumps(bad, ensure_ascii=False), "stub-allok-wrong")
        self.assertEqual(r["verdict"], "unknown")
        self.assertEqual(self.db.translate_log_count(), n0)

    def test_two_failures_but_partial_is_unknown_and_not_persisted(self):
        sid = self._sid()
        n0 = self.db.translate_log_count()
        bad = json.loads(GOOD_JSON)
        bad["verdict"] = "partial"
        bad["cause"] = "漏译"
        bad["points"] = [{"point": "a", "ok": False, "why": "漏"},
                         {"point": "b", "ok": False, "why": "错"}]
        r = self._check(sid, json.dumps(bad, ensure_ascii=False), "stub-twofail-partial")
        self.assertEqual(r["verdict"], "unknown")
        self.assertEqual(self.db.translate_log_count(), n0)

    def test_repeated_submit_same_request_id_counts_once(self):
        sid = self._sid()
        n0 = self.db.translate_log_count()
        calls = {"n": 0}

        def fake(prompt):
            calls["n"] += 1
            return GOOD_JSON

        translate._chat = fake
        body = {"sid": sid, "mode": "en2zh", "answer": "同一份答案", "request_id": "stub-repeat"}
        r1 = self.client.post("/api/translate/check", json=body).json()
        r2 = self.client.post("/api/translate/check", json=body).json()
        self.assertEqual(r1["verdict"], r2["verdict"])
        self.assertTrue(r2.get("cached"))
        self.assertEqual(calls["n"], 1, "同一 request_id 只调一次模型")
        self.assertEqual(self.db.translate_log_count(), n0 + 1, "同一 request_id 只记一条")


    def _partial_json(self):
        d = json.loads(GOOD_JSON)
        d["verdict"] = "partial"
        d["cause"] = "漏译"
        d["points"] = [{"point": "时间状语", "ok": True, "why": "已译"},
                       {"point": "年龄表达", "ok": False, "why": "漏译"}]
        return json.dumps(d, ensure_ascii=False)

    def _wrong_json(self):
        d = json.loads(GOOD_JSON)
        d["verdict"] = "wrong"
        d["cause"] = "漏译"
        d["points"] = [{"point": "时间状语", "ok": False, "why": "漏译"}]
        return json.dumps(d, ensure_ascii=False)

    def _check_sequence(self, sid, outputs, req):
        calls = []

        def fake(prompt):
            calls.append(prompt)
            return outputs[min(len(calls) - 1, len(outputs) - 1)]

        translate._chat = fake
        r = self.client.post("/api/translate/check",
                             json={"sid": sid, "mode": "en2zh", "answer": "测试译文",
                                   "request_id": req}).json()
        return r, calls

    def test_partial_second_opinion_can_upgrade_to_wrong(self):
        sid = self._sid()
        n0 = self.db.translate_log_count()
        r, calls = self._check_sequence(sid, [self._partial_json(), self._wrong_json()],
                                        "stub-second-wrong")
        self.assertEqual(len(calls), 2)
        self.assertIn("复核任务", calls[1])
        self.assertEqual(r["verdict"], "wrong")
        self.assertTrue(r.get("second_opinion"))
        self.assertEqual(self.db.translate_log_count(), n0 + 1)

    def test_partial_second_opinion_keeps_partial_when_second_is_correct(self):
        sid = self._sid()
        r, calls = self._check_sequence(sid, [self._partial_json(), GOOD_JSON],
                                        "stub-second-correct")
        self.assertEqual(len(calls), 2)
        self.assertEqual(r["verdict"], "partial", "第二次说 correct 也不能把 partial 升级")
        self.assertTrue(r.get("second_opinion"))

    def test_partial_second_opinion_invalid_keeps_partial(self):
        sid = self._sid()
        r, calls = self._check_sequence(sid, [self._partial_json(), "不是 JSON"],
                                        "stub-second-invalid")
        self.assertEqual(len(calls), 2)
        self.assertEqual(r["verdict"], "partial")
        self.assertFalse(r.get("second_opinion"))

    def test_non_partial_does_not_call_second_opinion(self):
        sid = self._sid()
        r, calls = self._check_sequence(sid, [GOOD_JSON], "stub-no-second-correct")
        self.assertEqual(r["verdict"], "correct")
        self.assertEqual(len(calls), 1)
        r, calls = self._check_sequence(sid, [self._wrong_json()], "stub-no-second-wrong")
        self.assertEqual(r["verdict"], "wrong")
        self.assertEqual(len(calls), 1)


class TestChatGuardrails(unittest.TestCase):
    """_chat：TLS 校验默认开启、2 次尝试、22 秒、短暂停顿后返回空。"""

    def test_retries_twice_with_tls_on(self):
        calls = []

        def fail(*args, **kwargs):
            calls.append(kwargs)
            raise RuntimeError("network down")

        with mock.patch.object(translate, "_CA_BUNDLE", True), \
                mock.patch.object(translate.httpx, "post", side_effect=fail), \
                mock.patch.object(translate.time, "sleep") as sleep, \
                mock.patch.dict(os.environ, {"DEEPSEEK_API_KEY": "test-key"}):
            self.assertEqual(translate._chat("x"), "")
        self.assertEqual(len(calls), 2)
        self.assertEqual(sleep.call_count, 1)
        for c in calls:
            self.assertIs(c["verify"], True, "不得关闭 TLS 校验")
            self.assertEqual(c["timeout"], 22)


class TestWordHints(unittest.TestCase):
    """提示词走共享管线：屈折归一、只保留词库词、跳过已学词。"""

    def test_hints_use_pipeline_and_skip_known(self):
        client = make_client()
        try:
            db = client.app.state.db
            hints = translate._extract_words(db, "She studies children's books with people.")
            self.assertIn("study", hints)
            self.assertIn("child", hints)
            self.assertNotIn("children's", hints)
            db.collect_word("study", source="test")
            hints2 = translate._extract_words(db, "She studies children's books with people.")
            self.assertNotIn("study", hints2, "已学词不应再出现在提示里")
        finally:
            client.__exit__(None, None, None)


class TestSentenceFileDiagnostics(unittest.TestCase):
    """坏/缺失句库文件不再静默：逐文件诊断可被 /stats 暴露。"""

    def test_broken_file_is_visible_while_good_file_loads(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "translate_sentences.json").write_text(
                json.dumps([{"en": "A test.", "zh": "一个测试。", "level": "easy"}]),
                encoding="utf-8")
            (root / "translate_phrases.json").write_text("{not valid json", encoding="utf-8")
            old_data, old_sent, old_diag = translate._DATA, translate._SENT, translate._SENT_DIAG
            translate._DATA, translate._SENT, translate._SENT_DIAG = root, None, []
            try:
                items = translate.load_sentences()
                diag = {x["file"]: x for x in translate._SENT_DIAG}
                self.assertEqual(len(items), 1)
                self.assertTrue(diag["translate_phrases.json"]["error"])
                self.assertEqual(diag["translate_extra.json"]["error"], "missing")
            finally:
                translate._DATA, translate._SENT, translate._SENT_DIAG = old_data, old_sent, old_diag


if __name__ == "__main__":
    unittest.main()

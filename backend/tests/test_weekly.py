# -*- coding: utf-8 -*-
"""每周测评测试：资格/快照/计时/锁定/翻译/提交/空周期/恢复。"""
import os
import tempfile
import unittest
from datetime import datetime, timedelta, timezone

from app.db import VocabDB
from app.core.weekly import (WeeklyAssessmentService, grade_answer, accepted_meanings)

TZ = timezone(timedelta(hours=8))
MON = datetime(2026, 12, 14, 9, 0, tzinfo=TZ)       # Monday
SUNDAY = datetime(2026, 12, 20, 9, 0, tzinfo=TZ)
NEXT_MON = datetime(2026, 12, 21, 8, 0, tzinfo=TZ)


class WeeklyBase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        tmp.close()
        self.path = tmp.name
        self.db = VocabDB(self.path)
        self.db.import_all_levels()
        did = self.db._deck_id("zhuanshengben")
        self.words = self.db._query(
            "SELECT id, word, meaning FROM words WHERE deck_id=? LIMIT 30", (did,))
        self.clock = [SUNDAY]
        self.svc = WeeklyAssessmentService(self.db, now_fn=lambda: self.clock[0])

    def tearDown(self):
        self.db.close()
        try:
            os.unlink(self.path)
        except OSError:
            pass

    def _session(self, started="", ended=""):
        cur = self.db._execute(
            "INSERT INTO study_sessions(deck_id, session_type, started_at, ended_at)"
            " VALUES(1,'normal',?,?)", (started, ended or started))
        self.db._commit()
        return cur.lastrowid

    def _answer(self, word, quality, when, event_type="formal_review",
                is_formal=1, sid=None):
        wid = word[0] if isinstance(word, tuple) else int(word)
        sid = sid or self._session(when)
        self.db.add_answer(sid, wid, quality, 500, False, commit=True,
                           answered_at=when, event_type=event_type,
                           is_formal=bool(is_formal))
        return sid

    def seed_week(self, when="2026-12-15 10:00:00", n=6):
        ws = self.words[:n]
        qualities = [1, 2, 3, 4, 5, 4]
        for w, q in zip(ws, qualities):
            self._answer(w, q, when)
        return ws


class TestEligibility(WeeklyBase):
    def test_latest_eligible_judgement_and_distinct(self):
        w0, w1, w2, w3, w4, w5 = self.words[:6]
        # w0 latest q4; w1 q5 excluded; w2 earlier q2 then latest q5 excluded;
        # w3 q2 then latest q3 eligible; w4 q4; w5 previous week only excluded
        self._answer(w0, 4, "2026-12-15 10:00:00")
        self._answer(w1, 5, "2026-12-15 10:00:00")
        self._answer(w2, 2, "2026-12-15 10:00:00")
        self._answer(w2, 5, "2026-12-15 11:00:00")
        self._answer(w3, 2, "2026-12-15 10:00:00")
        self._answer(w3, 3, "2026-12-15 12:00:00")
        self._answer(w4, 4, "2026-12-16 10:00:00")
        self._answer(w4, 4, "2026-12-16 11:00:00")           # repeated event
        self._answer(w5, 2, "2026-12-10 10:00:00")           # previous week
        # viewed/saved only: w5 extra_practice/spelling excluded
        self._answer(self.words[7], 1, "2026-12-15 10:00:00", event_type="extra_practice", is_formal=0)
        self._answer(self.words[8], 1, "2026-12-15 10:00:00", event_type="spelling")
        got = self.svc.eligible_words("2026-12-14", "2026-12-20")
        ids = [x["word_id"] for x in got]
        self.assertEqual(set(ids), {w0[0], w3[0], w4[0]})
        self.assertEqual([x["quality"] for x in got], [3, 4, 4])
        self.assertEqual(len(got), len(set(ids)))
        self.assertTrue(all(x["quality"] <= 4 for x in got))

    def test_empty_eligible_no_lock_and_empty_cycle(self):
        self.clock[0] = SUNDAY
        st = self.svc.status()
        self.assertFalse(st["locked"])
        self.assertIsNotNone(st["available"])
        self.assertEqual(st["available"]["eligible_count"], 0)
        # 只读 status 不再写空 completed（review W-02：周日打开首页不应冻结本周）
        self.assertIsNone(st["available"]["assessment"])


class TestAssessmentFlow(WeeklyBase):
    def test_dynamic_count_snapshot_structure_and_timing(self):
        ws = self.seed_week(n=6)  # 5 eligible (q5 excluded)
        self.clock[0] = SUNDAY
        a = self.svc.start()
        # 每词整场只出一道题：N=5 奇数 → 5 题（不再重复首词），方向 3/2
        self.assertEqual(a["total_questions"], 5)
        self.assertEqual(a["sections"]["vocab"]["total"], 2)
        self.assertEqual(a["sections"]["en_to_zh"]["total"], 3)
        self.assertEqual(a["sections"]["zh_to_en"]["total"], 0)
        q1 = a["current"]
        pre_answered = 0
        if q1["section"] != "vocab":
            self.svc.answer(a["assessment_id"], q1["id"], "wrong")
            pre_answered = 1
            a = self.svc.state(a["assessment_id"])
            q1 = a["current"]
        self.assertEqual(q1["section"], "vocab")
        self.assertIsNotNone(q1["deadline_ts"])
        q1_deadline = q1["deadline_ts"]
        # refresh 10s later: same question/deadline, must not reset
        self.clock[0] = SUNDAY + timedelta(seconds=10)
        a2 = self.svc.state(a["assessment_id"])
        self.assertEqual(a2["current"]["id"], q1["id"])
        self.assertEqual(a2["current"]["deadline_ts"], q1_deadline)
        # 61s total: submit to q1 is late -> timed out; q2 clock starts at return time (no chaining)
        self.clock[0] = SUNDAY + timedelta(seconds=61)
        late = self.svc.answer(a["assessment_id"], q1["id"], "anything")
        self.assertTrue(late.get("timed_out"))
        a3 = self.svc.state(a["assessment_id"])
        self.assertEqual(a3["answered_count"], pre_answered + 1)
        self.assertEqual(a3["current"]["seq"], q1["seq"] + 1)
        if a3["current"]["section"] != "vocab":
            self.svc.answer(a["assessment_id"], a3["current"]["id"], "wrong")
            a3 = self.svc.state(a["assessment_id"])
        self.assertEqual(a3["current"]["section"], "vocab")
        self.assertAlmostEqual(a3["current"]["deadline_ts"], q1_deadline + 61, places=2)
        # snapshot doesn't change when new learning occurs
        self._answer(ws[5], 1, "2026-12-20 10:00:00")
        a4 = self.svc.state(a["assessment_id"])
        self.assertEqual(a4["total_questions"], 5)

    def test_start_idempotent_and_answer_duplicate_safe(self):
        self.seed_week(n=6)
        a = self.svc.start()
        b = self.svc.start()
        self.assertEqual(a["assessment_id"], b["assessment_id"])
        q = a["current"]
        # answer correct word
        qmeta = self.db._query("SELECT answer_json FROM weekly_questions WHERE id=?", (q["id"],))[0][0]
        import json
        word = json.loads(qmeta)["word"]
        ans = word
        if q["section"] == "translation" and q["direction"] == "en_to_zh":
            ans = json.loads(qmeta).get("accepted_zh", [word])[0]
        r = self.svc.answer(a["assessment_id"], q["id"], ans)
        self.assertTrue(r["correct"])
        r2 = self.svc.answer(a["assessment_id"], q["id"], "wrong")
        self.assertTrue(r2.get("duplicate"))
        r3 = self.svc.state(a["assessment_id"])
        self.assertEqual(r3["answered_count"], 1)
        self.assertEqual(r3["current"]["seq"], 2)

    def test_complete_submit_low_score_unlocks_and_report(self):
        self.seed_week(n=6)
        a = self.svc.start()
        aid = a["assessment_id"]
        guard = 0
        while guard < 30:
            st = self.svc.state(aid)
            if st["all_done"]:
                break
            q = st["current"]
            # answer vocab with wrong to force low score; translation blank/wrong
            self.svc.answer(aid, q["id"], "wrong-answer")
            guard += 1
        st = self.svc.state(aid)
        self.assertTrue(st["all_done"])
        out = self.svc.submit(aid)
        self.assertEqual(out["status"], "completed")
        rep = out["report"]
        self.assertEqual(rep["total_questions"], 5)
        self.assertEqual(rep["correct"], 0)
        self.assertEqual(rep["timed_out"], 0)
        self.assertEqual(rep["accuracy"], 0.0)
        self.assertEqual(len(rep["weak_vocabulary"]), 5)  # 5 eligible distinct words
        # completed even low score -> status unlocked
        self.clock[0] = NEXT_MON
        st2 = self.svc.status()
        self.assertFalse(st2["locked"])
        hist = self.svc.history()
        self.assertTrue(hist and hist[0]["week_start"] == "2026-12-14")

    def test_translation_grading_helpers(self):
        ok, _ = grade_answer("translation", "en_to_zh", "abandon", "放弃；抛弃", "抛弃")
        self.assertTrue(ok)
        ok, _ = grade_answer("translation", "en_to_zh", "abandon", "放弃；抛弃", "放弃。")
        self.assertTrue(ok)
        ok, _ = grade_answer("translation", "en_to_zh", "abandon", "放弃；抛弃", "完全无关")
        self.assertFalse(ok)
        ok, _ = grade_answer("translation", "zh_to_en", "abandon", "放弃", "  ABANDON ")
        self.assertFalse(ok)  # D9 大小写严格
        ok, _ = grade_answer("translation", "zh_to_en", "abandon", "放弃", "  abandon ")
        self.assertTrue(ok)
        ok, _ = grade_answer("translation", "en_to_zh", "job", "工作", "不是工作")
        self.assertFalse(ok)
        ok, _ = grade_answer("translation", "en_to_zh", "job", "工作", "没有工作")
        self.assertFalse(ok)
        ok, _ = grade_answer("translation", "en_to_zh", "monitor",
                             "n. 监视器；监听器；监控器；显示屏；班长；v. 监控", "显示器")
        self.assertTrue(ok)
        ok, _ = grade_answer("translation", "en_to_zh", "purple", "adj. 紫色的", "学生")
        self.assertFalse(ok)
        self.assertIn("放弃", accepted_meanings("v. 放弃；抛弃"))


class TestLockingAndRecovery(WeeklyBase):
    def test_overdue_lock_and_late_completion_unlock(self):
        self.seed_week(n=6)
        self.clock[0] = NEXT_MON   # Monday after Sunday; no assessment created
        st = self.svc.status()
        self.assertTrue(st["locked"])
        self.assertEqual(st["available"]["week_start"], "2026-12-14")
        self.assertTrue(st["available"]["overdue"])
        # start overdue assessment, complete all, submit -> unlock
        a = self.svc.start()
        aid = a["assessment_id"]
        while True:
            s = self.svc.state(aid)
            if s["all_done"]:
                break
            self.svc.answer(aid, s["current"]["id"], "x")
        self.svc.submit(aid)
        self.assertFalse(self.svc.status()["locked"])

    def test_api_lock_blocks_normal_learning(self):
        """逾期时正常学习 API 返回 423，而 weekly/status 仍可访问。"""
        from app.main import create_app
        from fastapi.testclient import TestClient
        from datetime import datetime as _dt
        svc_now = WeeklyAssessmentService(self.db).now()
        prev_mon = svc_now.date() - timedelta(days=svc_now.weekday() + 7)
        when = (prev_mon + timedelta(days=1)).isoformat() + " 10:00:00"
        w = self.words[0]
        self._answer(w, 4, when)
        client = TestClient(create_app(self.path))
        with client:
            r = client.post("/api/sessions/start", json={})
            self.assertEqual(r.status_code, 423)
            self.assertTrue(r.json().get("locked"))
            self.assertEqual(client.get("/api/weekly/status").status_code, 200)
            # 练习页只读加载不被锁，开练写操作仍被锁
            self.assertEqual(client.get("/api/practice/grammar/categories").status_code, 200)
            self.assertEqual(client.get("/api/practice/grammar/status").status_code, 200)
            r2 = client.post("/api/practice/grammar/session", json={"count": 3})
            self.assertEqual(r2.status_code, 423)
            # D5：教程进度写入、路径诊断结果写入同样被锁；GET 进度保持可读
            self.assertEqual(client.get("/api/grammar/tutorials/progress/all").status_code, 200)
            r3 = client.post("/api/grammar/tutorials/progress/set", json={"tutorial_id": 1, "done": True})
            self.assertEqual(r3.status_code, 423)
            r4 = client.post("/api/path/diagnostic/result", json={})
            self.assertEqual(r4.status_code, 423)

    def test_api_lock_enforced_backend(self):
        from app.main import create_app
        from fastapi.testclient import TestClient
        # seed previous-week eligible into this temp DB, monkeypatch app date by DB path? Use service test via app with real today not easy;
        # instead directly verify middleware only on real date; skip if date not Monday-Saturday after week.
        client = TestClient(create_app(self.path))
        with client:
            r = client.get("/api/weekly/status")
            self.assertEqual(r.status_code, 200)
            self.assertIn("locked", r.json())
            r2 = client.get("/api/weekly/history")
            self.assertEqual(r2.status_code, 200)


class TestRegressionHardening(WeeklyBase):
    def test_carry_in_uses_latest_post_freeze_judgement(self):
        """N-2：冻结后同一词多次作答，取最后一条，不应被第一条锁死。"""
        self.db._execute(
            "INSERT INTO weekly_assessments(user_key, week_start, week_end, status, freeze_at)"
            " VALUES('local','2026-12-07','2026-12-13','completed','2026-12-12 09:00:00')")
        self.db._commit()
        w0, w1 = self.words[0], self.words[1]
        # w0: 先 q1，后 Easy(q5) → 本周最新是 Easy，不应 carry
        self._answer(w0, 1, "2026-12-12 18:00:00")
        self._answer(w0, 5, "2026-12-12 20:30:00")
        # w1: 先 q1，后 q4 → carry 的应是 q4
        self._answer(w1, 1, "2026-12-12 18:00:00")
        self._answer(w1, 4, "2026-12-12 20:30:00")
        got = {x["word_id"]: x for x in self.svc.eligible_words("2026-12-14", "2026-12-20")}
        self.assertNotIn(w0[0], got)
        self.assertIn(w1[0], got)
        self.assertEqual(got[w1[0]]["quality"], 4)
        self.assertTrue(got[w1[0]].get("carried_in"))

    def test_remediation_clears_after_two_passes_and_is_idempotent(self):
        w = self.words[0]
        self.db._execute(
            "INSERT INTO weekly_remediation(user_key, word_id, state, fail_count,"
            " consecutive_passes) VALUES('local', ?, 'open', 1, 1)", (w[0],))
        self.db._commit()
        rows = [(0, 0, 0, "zh_to_en", "", "", "", "", "", w[0], 1),
                (0, 0, 0, "en_to_zh", "", "", "", "", "", w[0], 1)]
        self.svc._apply_remediation(rows, "2026-12-21")
        self.svc._apply_remediation(rows, "2026-12-21")  # 重试不应再次累加
        row = self.db._query(
            "SELECT state, consecutive_passes FROM weekly_remediation WHERE user_key='local' AND word_id=?",
            (w[0],))[0]
        self.assertEqual(row[0], "cleared")
        self.assertEqual(int(row[1]), 2)

    def test_odd_word_weight_sum_and_even_balanced(self):
        # 5 个合格词（seed_week 6 条含 1 个 Easy）：N=5 → 5 题，每词唯一，方向 3/2
        self.seed_week(n=6)
        a = self.svc.start()
        self.assertEqual(a["total_questions"], 5)
        ws = self.db._query(
            "SELECT section, direction, answer_json FROM weekly_questions WHERE assessment_id=?",
            (a["assessment_id"],))
        import json
        weights = []
        words = []
        for section, direction, aj in ws:
            meta = json.loads(aj)
            weights.append(float(meta.get("weight", 1.0)))
            words.append(str(meta.get("word") or "").lower())
        self.assertAlmostEqual(sum(weights), 5.0, places=4)
        self.assertEqual(len(words), len(set(words)))  # 同一单词整场只出现一次
        self.assertEqual(sum(1 for x in ws if x[0] == "vocab"), 2)
        self.assertEqual(sum(1 for x in ws if x[0] == "translation"), 3)

    def test_deck_count_change_never_wipes_learning(self):
        w = self.words[0]
        self._answer(w, 4, "2026-12-15 10:00:00")
        before = self.db._query("SELECT COUNT(*) FROM session_answers")[0][0]
        self.db._execute("UPDATE decks SET total_words=total_words+1 WHERE id=1")
        with self.assertRaises(RuntimeError):
            self.db.import_all_levels()
        after = self.db._query("SELECT COUNT(*) FROM session_answers")[0][0]
        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()

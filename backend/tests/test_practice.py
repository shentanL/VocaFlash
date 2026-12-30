# -*- coding: utf-8 -*-
"""语法练习 + 真题练习引擎测试。"""
import tempfile
import unittest
import re
from pathlib import Path

from app.core.practice import PracticeService
from app.core.practice_notes import practice_note_targets


class TestPracticeService(unittest.TestCase):
    def setUp(self):
        self.svc = PracticeService()

    # ---------- 语法练习 ----------

    def test_grammar_questions_count(self):
        cats = self.svc.grammar_categories()
        self.assertGreater(len(cats), 5)  # 多种考点分类
        sess = self.svc.start_grammar(count=10)
        self.assertEqual(len(sess["questions"]), 10)
        self.assertGreaterEqual(sess["total"], 10)

    def test_grammar_answers_hidden_in_session(self):
        """练习中不暴露答案（先作答后反馈）。"""
        sess = self.svc.start_grammar(count=5)
        for q in sess["questions"]:
            self.assertNotIn("answer", q)
            self.assertIn("options", q)
            self.assertEqual(len(q["options"]), 4)

    def test_grammar_questions_expose_obsidian_note_targets(self):
        sess = self.svc.start_grammar(count=10)
        for q in sess["questions"]:
            self.assertTrue(q.get("note_targets"), f"题 {q['no']} 缺笔记目标")
            for t in q["note_targets"]:
                self.assertTrue(t.get("file"))
                self.assertTrue(t.get("heading"))
        real = next(x for x in self.svc._bank["questions"]
                    if x["question"].strip() == "I ____ TV last night.")
        targets = practice_note_targets(real)
        self.assertEqual(targets[0]["file"], "12-动词时态")
        self.assertEqual(targets[0]["heading"], "三、一般过去时")

    def test_all_bank_questions_have_precise_note_heading(self):
        for q in self.svc._bank["questions"]:
            targets = practice_note_targets(q)
            self.assertTrue(targets, f"题 {q['no']} 无笔记目标")
            for t in targets:
                self.assertTrue(t["file"])
                self.assertTrue(t["heading"])

    def test_grammar_answer_correct(self):
        sess = self.svc.start_grammar(count=5)
        q = sess["questions"][0]
        # 用正确答案作答
        all_q = self.svc._bank["questions"]
        real = next(x for x in all_q if x["no"] == q["no"])
        res = self.svc.answer_grammar(sess["session_id"], q["no"], real["answer"])
        self.assertTrue(res["correct"])
        self.assertEqual(res["correct_answer"], real["answer"])
        self.assertTrue(res["explanation"])  # 有解析
        self.assertTrue(res["category"])     # 有考点分类

    def test_grammar_answer_wrong_gives_feedback(self):
        sess = self.svc.start_grammar(count=3)
        q = sess["questions"][0]
        real = next(x for x in self.svc._bank["questions"] if x["no"] == q["no"])
        wrong = next(k for k in q["options"] if k != real["answer"])
        res = self.svc.answer_grammar(sess["session_id"], q["no"], wrong)
        self.assertFalse(res["correct"])
        self.assertEqual(res["your_answer"], wrong)
        self.assertIn("explanation", res)

    def test_grammar_session_progress_and_done(self):
        sess = self.svc.start_grammar(count=3)
        for q in sess["questions"]:
            res = self.svc.answer_grammar(sess["session_id"], q["no"], "A")
            self.assertIn("progress", res)
            self.assertIn("done", res)
        self.assertTrue(res["done"])
        self.assertEqual(res["progress"]["answered"], 3)

    def test_grammar_duplicate_answer_rejected(self):
        sess = self.svc.start_grammar(count=3)
        q = sess["questions"][0]
        self.svc.answer_grammar(sess["session_id"], q["no"], "A")
        with self.assertRaises(ValueError):
            self.svc.answer_grammar(sess["session_id"], q["no"], "B")

    def test_feedback_rows_are_block_not_flex(self):
        """解析里的 linkWords() 会生成大量 inline span；.fb-row 若用 flex 会把整段拆成散列。"""
        css = (Path(__file__).resolve().parent.parent / "frontend" / "assets" / "app.css").read_text(encoding="utf-8")
        m = re.search(r"\.fb-row\s*\{([^}]*)\}", css)
        self.assertIsNotNone(m)
        if m is None:
            return
        self.assertNotIn("display:flex", m.group(1).replace(" ", ""))

    def test_grammar_bank_explanations_quality(self):
        """题库解析数据质量：无重复句号/爬虫垃圾/错配模板，解析里的选项与答案一致。"""
        self.assertFalse(any(q.get("source") == "浙江专升本真题"
                             for q in self.svc._bank["questions"]),
                         "外省占位真题已下架，不得回流")
        for q in self.svc._bank["questions"]:
            e = q.get("explanation") or ""
            self.assertTrue(e.strip(), f"题 {q['no']} 无解析")
            self.assertNotIn("。。", e, f"题 {q['no']} 有重复句号")
            self.assertNotIn("微信扫描", e, f"题 {q['no']} 混入网页垃圾")
            self.assertNotIn("Z大", e, f"题 {q['no']} 有错字")
            self.assertFalse(e.startswith("【真题】"), f"题 {q['no']} 只有来源行没有解析")
            self.assertNotIn("其余选项冠词/数词形式不对", e, f"题 {q['no']} 仍是通用模板")
            m = re.search(r"空格处应选\s*([A-D])", e)
            if m:
                self.assertEqual(m.group(1), q["answer"], f"题 {q['no']} 解析字母与答案不一致")
            mex = re.search(r"【排除】(.*?)(?=\n【|$)", e, re.S)
            if mex:
                body = mex.group(1)
                opts = q.get("options") or {}
                mentions = bool(re.search(r"(?<![A-Za-z])[A-D](?![A-Za-z])", body)) or any(
                    len(str(v).strip()) >= 2 and str(v).strip().lower() in body.lower()
                    for v in opts.values())
                self.assertTrue(mentions, f"题 {q['no']} 的【排除】没有针对具体选项")
        for q in self.svc._bank["questions"]:
            if "【考点】" in (q.get("explanation") or ""):
                kd = re.search(r"【考点】(.*?)(?=\n【)", q["explanation"], re.S).group(1).strip()
                self.assertTrue(kd, f"题 {q['no']} 【考点】为空")
        q32 = next(q for q in self.svc._bank["questions"] if q["no"] == 32)
        self.assertNotIn("sex presses", q32["question"])
        q68 = next(q for q in self.svc._bank["questions"] if q["no"] == 68)
        self.assertNotIn("数词", q68["explanation"].split("【解析】")[0])
        q475 = next(q for q in self.svc._bank["questions"] if q["no"] == 475)
        self.assertEqual(q475["answer"], "B", "I have ___ apple and ___ orange 应为 an; an")

    def test_grammar_categories_ordered_by_learning_difficulty(self):
        cats = self.svc.grammar_categories()
        groups = [self.svc._cat_group(c) for c in cats]
        self.assertEqual(list(dict.fromkeys(groups)),
                         ["词法", "词汇", "动词", "从句", "句式", "其他"])
        diffs = {}
        for q in self.svc._bank["questions"]:
            if q.get("category"):
                diffs.setdefault(q["category"], []).append(int(q.get("difficulty", 2) or 2))
        for g in dict.fromkeys(groups):
            in_group = [c for c in cats if self.svc._cat_group(c) == g]
            avgs = [sum(diffs[c]) / len(diffs[c]) for c in in_group]
            self.assertEqual(avgs, sorted(avgs), f"{g} 组内未按平均难度升序: {in_group}")

    def test_grammar_category_filter(self):
        cats = self.svc.grammar_categories()
        sess = self.svc.start_grammar(category=cats[0], count=50)
        # 过滤后题目都属该分类
        for q in sess["questions"]:
            real = next(x for x in self.svc._bank["questions"] if x["no"] == q["no"])
            self.assertEqual(real["category"], cats[0])

    # ---------- 真题练习 ----------

    def test_exam_list(self):
        exams = self.svc.list_exams()
        self.assertGreaterEqual(len(exams), 1)
        self.assertIn("sections", exams[0])
        self.assertTrue(exams[0]["title"])

    def _exam_with(self, section_type: str) -> dict | None:
        for exam in self.svc.list_exams():
            if any(s["type"] == section_type for s in exam["sections"]):
                return exam
        return None

    def test_exam_reading_session(self):
        exam = self._exam_with("reading")
        if exam is None:
            self.skipTest("真题无阅读节")
        sess = self.svc.start_exam(exam["source"], section_type="reading")
        self.assertGreater(len(sess["questions"]), 0)
        q = sess["questions"][0]
        self.assertNotIn("answer", q)  # 隐藏答案
        self.assertEqual(len(q["options"]), 4)

    def test_exam_cloze_session(self):
        exam = self._exam_with("cloze")
        if exam is None:
            self.skipTest("真题无完形节")
        # 选择题量最大的 cloze 小节（七选五5/选词10/完形20）
        full = next(e for e in self.svc._exam_bank if e["source"] == exam["source"])
        cloze = max((s for s in full["sections"] if s["type"] == "cloze"),
                    key=lambda s: len(s["questions"]))
        idx = full["sections"].index(cloze)
        sess = self.svc.start_exam(exam["source"], section_id=f"{exam['source']}__{idx}")
        self.assertTrue(sess["passage"])
        self.assertGreater(len(sess["questions"]), 5)
        self.assertIn(sess["format"], ("choice", "banked"))

    def test_exam_answer_correct(self):
        exam = self._exam_with("reading")
        if exam is None:
            self.skipTest("无阅读节")
        sess = self.svc.start_exam(exam["source"], section_type="reading")
        full = next(e for e in self.svc._exam_bank if e["source"] == exam["source"])
        read = next(s for s in full["sections"] if s["type"] == "reading")
        real = next(q for q in read["questions"] if q["no"] == sess["questions"][0]["no"])
        res = self.svc.answer_exam(sess["session_id"], real["no"], real["answer"])
        self.assertTrue(res["correct"])
        self.assertEqual(res["correct_answer"], real["answer"])

    def test_zj_full_papers_coverage(self):
        """浙江完整卷：题型全覆盖 + 题号 1-71 连续 + 选项/答案合法。"""
        full = [e for e in self.svc._exam_bank if "完整卷" in e.get("source", "")]
        self.assertGreaterEqual(len(full), 9, "应有 2017-2025 共 9 套完整卷")
        for e in full:
            secs = e["sections"]
            titles = [s.get("title", "") for s in secs]
            reads = sum(1 for s in secs if s["type"] == "reading" and "完形" not in s.get("title",""))
            clozes = sum(1 for s in secs if "七选五" in s.get("title","") or "选词" in s.get("title","") or "完形" in s.get("title",""))
            self.assertGreaterEqual(reads, 4, f"{e['source']} 阅读篇数不足")
            self.assertGreaterEqual(clozes, 3, f"{e['source']} 完形类节数不足")
            for need in ("saq", "translation", "writing"):
                self.assertIn(need, [s["type"] for s in secs], f"{e['source']} 缺 {need}")
            # 题号连续
            nos = [q["no"] for s in secs for q in s.get("questions", [])]
            self.assertEqual(sorted(nos), list(range(1, 72)), f"{e['source']} 题号不连续 1-71")
            # 每节答案/选项合法
            for s in secs:
                title = s.get("title", "")
                if s["type"] == "reading" or "完形" in title:
                    for q in s["questions"]:
                        self.assertEqual(len(q.get("options", {})), 4, f"{e['source']} 题{q['no']} 选项数 != 4")
                        self.assertIn(q["answer"], q.get("options", {}), f"{e['source']} 题{q['no']} 答案不在选项内")
                if "七选五" in title:
                    keys = [o["key"] for o in s.get("options", [])]
                    self.assertEqual(len(keys), 7, f"{e['source']} 七选五选项池 != 7")
                    for q in s["questions"]:
                        self.assertIn(q["answer"], keys, f"{e['source']} 七选五题{q['no']} 答案不在池内")
                if "选词" in title:
                    keys = [o["key"] for o in s.get("options", [])]
                    self.assertEqual(len(keys), 15, f"{e['source']} 选词选项池 != 15")
                    for q in s["questions"]:
                        self.assertIn(q["answer"], keys, f"{e['source']} 选词题{q['no']} 答案不在池内")
                if s["type"] == "saq" or s["type"] == "translation":
                    for q in s["questions"]:
                        self.assertTrue(q.get("answer"), f"{e['source']} {s['type']}题{q['no']} 无答案")

    def test_zj_banked_wrong_answer_goes_wrongbook(self):
        """banked 模式答错不应抛 KeyError（旧 bug：question 字段缺失）。"""
        exam = next((e for e in self.svc._exam_bank if e["source"] == "2025_浙江_官方完整卷"), None)
        if exam is None:
            self.skipTest("无 2025 浙江完整卷")
        idx = next(i for i, s in enumerate(exam["sections"]) if "七选五" in s.get("title", ""))
        sess = self.svc.start_exam(exam["source"], section_id=f"{exam['source']}__{idx}")
        q0 = sess["questions"][0]
        wrong = next(k for k in q0["options"] if k != q0["answer"])
        res = self.svc.answer_exam(sess["session_id"], q0["no"], wrong)
        self.assertFalse(res["correct"])
        self.assertEqual(res["correct_answer"], q0["answer"])

    def test_practice_stats_landing(self):
        """真题作答落库：practice_stats 累计 correct/wrong/selfcheck。"""
        if self.svc._db is None:
            self.skipTest("无 db")
        db = self.svc._db
        db.record_practice_answer("reading", True)
        db.record_practice_answer("reading", False)
        db.record_selfcheck("translation")
        ps = db.practice_stats_all()
        self.assertEqual(ps.get("reading", {}).get("correct", 0), 1)
        self.assertEqual(ps.get("reading", {}).get("wrong", 0), 1)
        self.assertEqual(ps.get("translation", {}).get("selfcheck", 0), 1)

    def test_zj_full_banked_session(self):
        """七选五/选词填空用选项池（banked）作答。"""
        exam = next((e for e in self.svc._exam_bank if e["source"] == "2025_浙江_官方完整卷"), None)
        if exam is None:
            self.skipTest("无 2025 浙江完整卷")
        for i, s in enumerate(exam["sections"]):
            if "七选五" in s.get("title", ""):
                sess = self.svc.start_exam(exam["source"], section_id=f"{exam['source']}__{i}")
                self.assertEqual(sess["format"], "banked")
                q0 = sess["questions"][0]
                self.assertIn(q0["answer"], q0["options"])
                res = self.svc.answer_exam(sess["session_id"], q0["no"], q0["answer"])
                self.assertTrue(res["correct"])
                return
        self.fail("未找到七选五小节")

# ---------- ADHD 化新增 ----------

    def test_grammar_micro_mode(self):
        """micro 模式默认 5 题短题组，带预计时长。"""
        sess = self.svc.start_grammar(mode="micro")
        self.assertEqual(sess["mode"], "micro")
        self.assertEqual(len(sess["questions"]), 5)
        self.assertGreater(sess["est_minutes"], 0)

    def test_grammar_explicit_count_overrides_mode(self):
        sess = self.svc.start_grammar(mode="micro", count=3)
        self.assertEqual(len(sess["questions"]), 3)

    def test_grammar_session_has_hint_and_difficulty(self):
        """会话每题带提示与难度，但不暴露答案。"""
        sess = self.svc.start_grammar(count=6)
        for q in sess["questions"]:
            self.assertNotIn("answer", q)
            self.assertIn("hint", q)
            self.assertIn("difficulty", q)
            self.assertIn(q["difficulty"], (1, 2, 3))

    def test_grammar_easy_first_ordering(self):
        """先易后难：会话内难度单调不减。"""
        sess = self.svc.start_grammar(count=12)
        diffs = [q["difficulty"] for q in sess["questions"]]
        self.assertEqual(diffs, sorted(diffs))

    def test_grammar_answer_returns_adhd_fields(self):
        sess = self.svc.start_grammar(count=3)
        q = sess["questions"][0]
        real = next(x for x in self.svc._bank["questions"] if x["no"] == q["no"])
        res = self.svc.answer_grammar(sess["session_id"], q["no"], real["answer"])
        self.assertIn("hint", res)
        self.assertIn("mnemonic", res)
        self.assertIn("difficulty", res)
        self.assertIn("streak", res)
        self.assertIn("encouragement", res)
        self.assertIn("tutorial_id", res)
        self.assertTrue(res["encouragement"])

    def test_grammar_streak_increments_and_resets(self):
        sess = self.svc.start_grammar(count=4)
        qs = sess["questions"]
        real = {x["no"]: x for x in self.svc._bank["questions"]}
        # 连对 2 题
        r1 = self.svc.answer_grammar(sess["session_id"], qs[0]["no"], real[qs[0]["no"]]["answer"])
        r2 = self.svc.answer_grammar(sess["session_id"], qs[1]["no"], real[qs[1]["no"]]["answer"])
        self.assertEqual(r1["streak"], 1)
        self.assertEqual(r2["streak"], 2)
        # 答错 → 连胜清零
        wrong = next(k for k in qs[2]["options"] if k != real[qs[2]["no"]]["answer"])
        r3 = self.svc.answer_grammar(sess["session_id"], qs[2]["no"], wrong)
        self.assertEqual(r3["streak"], 0)
        self.assertFalse(r3["correct"])

    def test_grammar_summary_on_done(self):
        sess = self.svc.start_grammar(count=3)
        qs = sess["questions"]
        real = {x["no"]: x for x in self.svc._bank["questions"]}
        res = None
        for q in qs:
            res = self.svc.answer_grammar(sess["session_id"], q["no"], real[q["no"]]["answer"])
        self.assertTrue(res["done"])
        self.assertIn("summary", res)
        s = res["summary"]
        self.assertEqual(s["correct"], 3)
        self.assertEqual(s["wrong"], 0)
        self.assertEqual(s["accuracy"], 100.0)
        self.assertIn("weak_categories", s)
        self.assertIn("message", s)

    # ---------- 智能选卷：去重 + 掌握跳过 + 薄弱复习 ----------

    def _db_svc(self):
        import os
        from app.db import VocabDB
        db = VocabDB(os.path.join(tempfile.mkdtemp(), "t.db"))
        return db, PracticeService(db=db)

    def test_grammar_no_repeat_after_answer(self):
        """作答过的题不再出现在后续会话（去重核心）。"""
        db, svc = self._db_svc()
        bank = {q["no"]: q for q in svc._bank["questions"]}
        answered = set()
        for _ in range(3):
            sess = svc.start_grammar(count=10)
            for q in sess["questions"]:
                svc.answer_grammar(sess["session_id"], q["no"], bank[q["no"]]["answer"])
            overlap = answered & {q["no"] for q in sess["questions"]}
            self.assertEqual(overlap, set())
            answered |= {q["no"] for q in sess["questions"]}
        self.assertGreaterEqual(len(answered), 30)

    def test_wp7_grammar_spacing_ladder_and_due(self):
        """WP7：1/3/7… 语法间隔写库；到期题优先；能力状态给出推荐考点。"""
        db, svc = self._db_svc()
        qno = svc._bank["questions"][0]["no"]
        db.record_grammar_answer(qno, True)
        row = db._query("SELECT interval_days, due_date FROM grammar_seen WHERE question_no=?", (qno,))[0]
        self.assertEqual(row[0], 1)
        self.assertTrue(row[1])
        db._execute("UPDATE grammar_seen SET interval_days=1, due_date='2020-01-01' WHERE question_no=?", (qno,))
        db._commit()
        db.record_grammar_answer(qno, True)
        row2 = db._query("SELECT interval_days FROM grammar_seen WHERE question_no=?", (qno,))[0]
        self.assertEqual(row2[0], 3)
        db.record_grammar_answer(qno, False)
        row3 = db._query("SELECT interval_days FROM grammar_seen WHERE question_no=?", (qno,))[0]
        self.assertEqual(row3[0], 1)
        st = svc.grammar_status()
        self.assertIn("recommended", st)
        if st["recommended"]:
            self.assertIn(st["recommended"]["category"], [c["category"] for c in st["categories"]])

    def test_wp9_timing_and_passage_suggestions(self):
        db, svc = self._db_svc()
        r = db.record_practice_timing(99, 1, 12345)
        self.assertEqual(r["elapsed_ms"], 12345)
        sm = db.practice_timing_summary()
        self.assertGreaterEqual(sm["n"], 1)
        self.assertIsInstance(svc.suggest_passage_words("Photosynthesis transforms sunlight."), list)

    def test_grammar_mastered_tier_skipped(self):
        """难度档答对>=8次后整体跳过，避免反复出基础题。"""
        db, svc = self._db_svc()
        d1 = [q for q in svc._bank["questions"] if q.get("difficulty") == 1 and q.get("answer")][:9]
        for q in d1:
            db.record_grammar_answer(q["no"], True)
        sess = svc.start_grammar(count=20)
        diffs = [q["difficulty"] for q in sess["questions"]]
        self.assertNotIn(1, diffs)

    def test_grammar_status_counts(self):
        """状态接口：未做/待复习/总数正确。"""
        db, svc = self._db_svc()
        st = svc.grammar_status()
        self.assertEqual(st["total"]["total"], len(svc._bank["questions"]))  # 2026-12-24 扩充语法/词法题库后与题库总数一致
        self.assertEqual(st["total"]["unseen"], len(svc._bank["questions"]))
        # 答错一题 → 计入待复习
        sess = svc.start_grammar(count=3)
        q = sess["questions"][0]
        bank = {x["no"]: x for x in svc._bank["questions"]}
        wrong = next(k for k in q["options"] if k != bank[q["no"]]["answer"])
        svc.answer_grammar(sess["session_id"], q["no"], wrong)
        st2 = svc.grammar_status()
        self.assertEqual(st2["total"]["unseen"], len(svc._bank["questions"]) - 1)
        self.assertGreaterEqual(st2["total"]["review"], 1)

    def test_grammar_new_review_flags(self):
        """会话内每题带 is_new 标记 + 整体 new/review 计数。"""
        _, svc = self._db_svc()
        sess = svc.start_grammar(count=6)
        self.assertEqual(sess["new_count"], 6)
        self.assertEqual(sess["review_count"], 0)
        for q in sess["questions"]:
            self.assertTrue(q["is_new"])


if __name__ == "__main__":
    unittest.main()

    # ---------- ADHD 化新增 ----------

    def test_grammar_micro_mode(self):
        """micro 模式默认 5 题短题组，带预计时长。"""
        sess = self.svc.start_grammar(mode="micro")
        self.assertEqual(sess["mode"], "micro")
        self.assertEqual(len(sess["questions"]), 5)
        self.assertGreater(sess["est_minutes"], 0)

    def test_grammar_explicit_count_overrides_mode(self):
        sess = self.svc.start_grammar(mode="micro", count=3)
        self.assertEqual(len(sess["questions"]), 3)

    def test_grammar_session_has_hint_and_difficulty(self):
        """会话每题带提示与难度，但不暴露答案。"""
        sess = self.svc.start_grammar(count=6)
        for q in sess["questions"]:
            self.assertNotIn("answer", q)
            self.assertIn("hint", q)
            self.assertIn("difficulty", q)
            self.assertIn(q["difficulty"], (1, 2, 3))

    def test_grammar_easy_first_ordering(self):
        """先易后难：会话内难度单调不减。"""
        sess = self.svc.start_grammar(count=12)
        diffs = [q["difficulty"] for q in sess["questions"]]
        self.assertEqual(diffs, sorted(diffs))

    def test_grammar_answer_returns_adhd_fields(self):
        sess = self.svc.start_grammar(count=3)
        q = sess["questions"][0]
        real = next(x for x in self.svc._bank["questions"] if x["no"] == q["no"])
        res = self.svc.answer_grammar(sess["session_id"], q["no"], real["answer"])
        self.assertIn("hint", res)
        self.assertIn("mnemonic", res)
        self.assertIn("difficulty", res)
        self.assertIn("streak", res)
        self.assertIn("encouragement", res)
        self.assertIn("tutorial_id", res)
        self.assertTrue(res["encouragement"])

    def test_grammar_streak_increments_and_resets(self):
        sess = self.svc.start_grammar(count=4)
        qs = sess["questions"]
        real = {x["no"]: x for x in self.svc._bank["questions"]}
        # 连对 2 题
        r1 = self.svc.answer_grammar(sess["session_id"], qs[0]["no"], real[qs[0]["no"]]["answer"])
        r2 = self.svc.answer_grammar(sess["session_id"], qs[1]["no"], real[qs[1]["no"]]["answer"])
        self.assertEqual(r1["streak"], 1)
        self.assertEqual(r2["streak"], 2)
        # 答错 → 连胜清零
        wrong = next(k for k in qs[2]["options"] if k != real[qs[2]["no"]]["answer"])
        r3 = self.svc.answer_grammar(sess["session_id"], qs[2]["no"], wrong)
        self.assertEqual(r3["streak"], 0)
        self.assertFalse(r3["correct"])

    def test_grammar_summary_on_done(self):
        sess = self.svc.start_grammar(count=3)
        qs = sess["questions"]
        real = {x["no"]: x for x in self.svc._bank["questions"]}
        res = None
        for q in qs:
            res = self.svc.answer_grammar(sess["session_id"], q["no"], real[q["no"]]["answer"])
        self.assertTrue(res["done"])
        self.assertIn("summary", res)
        s = res["summary"]
        self.assertEqual(s["correct"], 3)
        self.assertEqual(s["wrong"], 0)
        self.assertEqual(s["accuracy"], 100.0)
        self.assertIn("weak_categories", s)
        self.assertIn("message", s)
class TestCustomPractice(unittest.TestCase):
    """自建练习题库（拍照识别添加试题后练习）。"""

    def _db(self):
        import tempfile
        from app.db import VocabDB
        tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        tmp.close()
        db = VocabDB(tmp.name)
        return db, tmp.name

    def test_custom_add_list_delete(self):
        db, path = self._db()
        try:
            ids = db.add_custom_questions([
                {"question": "The book ___ on the desk is mine.",
                 "options": {"A": "lying", "B": "laying", "C": "lie", "D": "lies"},
                 "correct_answer": "A", "category": "非谓语动词"},
                {"question": "翻译：我很高兴见到你。",
                 "correct_answer": "I am glad to see you.", "category": "翻译·英译汉"},
            ])
            self.assertEqual(len(ids), 2)
            self.assertEqual(db.count_custom_questions(), 2)
            items = db.custom_questions()
            self.assertEqual(len(items), 2)
            # custom_questions 按 id 倒序：items[0] 是后插入的翻译题（无选项）
            self.assertEqual(items[1]["options"]["A"], "lying")
            self.assertEqual(items[0]["question"], "翻译：我很高兴见到你。")
            self.assertTrue(db.delete_custom_question(ids[0]))
            self.assertEqual(db.count_custom_questions(), 1)
        finally:
            db.close()
            import os
            try:
                os.unlink(path)
            except OSError:
                pass

    def test_custom_session_and_answer(self):
        db, path = self._db()
        try:
            db.add_custom_questions([
                {"question": "Q1", "options": {"A": "a1", "B": "b1"}, "correct_answer": "B", "category": "自建"},
                {"question": "Q2", "options": {"A": "a2", "B": "b2"}, "correct_answer": "A", "category": "自建"},
            ])
            svc = PracticeService(db=db)
            sess = svc.start_custom(count=2)
            self.assertEqual(sess["total"], 2)
            # 习习会话里不暴露选择题答案
            for q in sess["questions"]:
                self.assertNotIn("answer", q)
                self.assertIn("options", q)
            first = sess["questions"][0]
            res = svc.answer_custom(sess["session_id"], first["no"], list(first["options"].keys())[0])
            self.assertIn("correct", res)
            self.assertIn("correct_answer", res)
            self.assertIn("explanation", res)
            last = None
            for q in sess["questions"][1:]:
                last = svc.answer_custom(sess["session_id"], q["no"], list(q["options"].keys())[0])
            self.assertTrue(last["done"])
            self.assertIn("summary", last)
            self.assertIn("accuracy", last["summary"])
        finally:
            db.close()
            import os
            try:
                os.unlink(path)
            except OSError:
                pass

    def test_custom_no_questions(self):
        db, path = self._db()
        try:
            svc = PracticeService(db=db)
            with self.assertRaises(ValueError):
                svc.start_custom()
        finally:
            db.close()
            import os
            try:
                os.unlink(path)
            except OSError:
                pass

    def test_custom_source_filter(self):
        """一个文档 = 一套：按 source 过滤练习。"""
        db, path = self._db()
        try:
            db.add_custom_questions([
                {"question": "D1Q1", "options": {"A": "a", "B": "b"}, "correct_answer": "A", "source": "Day 1.docx"},
                {"question": "D1Q2", "options": {"A": "a", "B": "b"}, "correct_answer": "B", "source": "Day 1.docx"},
                {"question": "D2Q1", "options": {"A": "a", "B": "b"}, "correct_answer": "A", "source": "Day 2.docx"},
            ])
            svc = PracticeService(db=db)
            st = svc.custom_status()
            self.assertEqual(st["total"], 3)
            sets = {s["source"]: s["count"] for s in st["sets"]}
            self.assertEqual(sets, {"Day 1.docx": 2, "Day 2.docx": 1})
            sess = svc.start_custom(count=10, source="Day 1.docx")
            self.assertEqual(sess["total"], 2)
            self.assertEqual(sess["source"], "Day 1.docx")
        finally:
            db.close()
            import os
            try:
                os.unlink(path)
            except OSError:
                pass

    def test_custom_selfcheck_no_options(self):
        db, path = self._db()
        try:
            db.add_custom_questions([
                {"question": "翻译：你好。", "correct_answer": "Hello.", "category": "翻译"},
            ])
            svc = PracticeService(db=db)
            sess = svc.start_custom()
            self.assertEqual(sess["total"], 1)
            q = sess["questions"][0]
            self.assertEqual(q["type"], "selfcheck")
            self.assertEqual(q["answer"], "Hello.")
            res = svc.answer_custom(sess["session_id"], q["no"], None, rating=1)
            self.assertTrue(res["correct"])
            self.assertEqual(res["your_answer"], "记住了")
        finally:
            db.close()
            import os
            try:
                os.unlink(path)
            except OSError:
                pass

    def test_custom_qtype_difficulty_roundtrip(self):
        """超星式：题型+难度入库、查询、逐题校对全链路。"""
        db, path = self._db()
        try:
            ids = db.add_custom_questions([
                {"question": "Q1", "options": {"A": "a", "B": "b"},
                 "correct_answer": "A", "qtype": "单选题", "difficulty": 1},
                {"question": "翻译：你好吗？", "correct_answer": "How are you?",
                 "qtype": "翻译题", "difficulty": 3},
            ])
            items = db.custom_questions()
            by_id = {it["id"]: it for it in items}
            q1 = by_id[ids[0]]
            self.assertEqual(q1["qtype"], "单选题")
            self.assertEqual(q1["difficulty"], 1)
            q2 = by_id[ids[1]]
            self.assertEqual(q2["qtype"], "翻译题")
            self.assertEqual(q2["difficulty"], 3)
            # 逐题校对
            self.assertTrue(db.update_custom_meta(ids[0], qtype="判断题", difficulty=2))
            it = db.custom_questions()
            got = next(x for x in it if x["id"] == ids[0])
            self.assertEqual(got["qtype"], "判断题")
            self.assertEqual(got["difficulty"], 2)
        finally:
            db.close()
            import os
            try:
                os.unlink(path)
            except OSError:
                pass

    def test_custom_compose(self):
        """超星式组卷：按题型+难度抽题，组成新卷立即开练。"""
        db, path = self._db()
        try:
            db.add_custom_questions([
                {"question": "S1", "options": {"A": "a", "B": "b"}, "correct_answer": "A",
                 "qtype": "单选题", "difficulty": 1, "source": "D1.docx"},
                {"question": "S2", "options": {"A": "a", "B": "b"}, "correct_answer": "B",
                 "qtype": "单选题", "difficulty": 2, "source": "D1.docx"},
                {"question": "翻译：hello", "correct_answer": "你好",
                 "qtype": "翻译题", "difficulty": 3, "source": "D2.docx"},
            ])
            pool = db.custom_compose(qtypes=["单选题"],
                                     difficulty_min=1, difficulty_max=2, limit=10)
            self.assertEqual(len(pool), 2)
            for it in pool:
                self.assertEqual(it["qtype"], "单选题")
                self.assertLessEqual(it["difficulty"], 2)
            svc = PracticeService(db=db)
            sess = svc.start_custom_from_items(pool, source="D1.docx", mode="compose")
            self.assertEqual(sess["mode"], "compose")
            self.assertEqual(sess["total"], 2)
            self.assertEqual(sess["source"], "D1.docx")
            self.assertEqual(sess["questions"][0]["qtype"], "单选题")
            self.assertIn(sess["questions"][0]["difficulty"], (1, 2))
            # 组合无题
            empty = db.custom_compose(qtypes=["写作题"], limit=5)
            self.assertEqual(empty, [])
        finally:
            db.close()
            import os
            try:
                os.unlink(path)
            except OSError:
                pass


    def test_resume_refreshes_custom_context_from_db(self):
        """旧会话快照的分段过时后，恢复时以库里最新大题干为准。"""
        db, path = self._db()
        try:
            old_ctx = "\n".join("Line %d old" % i for i in range(1, 13))
            ids = db.add_custom_questions([
                {"question": "Why do people like cats?", "options": {"A": "a", "B": "b"},
                 "correct_answer": "A", "category": "阅读", "context": old_ctx},
            ])
            svc = PracticeService(db=db)
            sess = svc.start_custom(count=1)
            # 会话快照还是旧分段
            self.assertEqual(sess["questions"][0]["context"].count("\n"), 11)
            # 库里大题干已迁移为 3 段 + 首行缩进
            new_ctx = "\u3000\u3000P1 first.\n\u3000\u3000P2 second.\n\u3000\u3000P3 third."
            import sqlite3
            con = sqlite3.connect(path)
            con.execute("UPDATE custom_questions SET context=? WHERE id=?", (new_ctx, ids[0]))
            con.commit()
            con.close()
            res = svc.resume(sess["session_id"])
            q = res["questions"][0]
            self.assertEqual(q["context"], new_ctx)
            self.assertEqual(len(q["context"].split("\n")), 3)
        finally:
            db.close()
            import os
            try:
                os.unlink(path)
            except OSError:
                pass


    def test_answer_wrong_writes_fresh_context_to_wrongbank(self):
        """答错进错题本时，大题干取库里最新版本（旧会话快照不写回过时分段）。"""
        db, path = self._db()
        try:
            old_ctx = "\n".join("Old line %d" % i for i in range(1, 13))
            ids = db.add_custom_questions([
                {"question": "Why do people like cats?", "options": {"A": "a", "B": "b"},
                 "correct_answer": "A", "category": "阅读", "context": old_ctx},
            ])
            from app.core.wrongbank import WrongBankService
            wb = WrongBankService(db)
            svc = PracticeService(db=db, wrong_bank=wb)
            sess = svc.start_custom(count=1)
            new_ctx = "\u3000\u3000P1 first.\n\u3000\u3000P2 second.\n\u3000\u3000P3 third."
            import sqlite3
            con = sqlite3.connect(path)
            con.execute("UPDATE custom_questions SET context=? WHERE id=?", (new_ctx, ids[0]))
            con.commit()
            con.close()
            # 答错 → 错题本里的 context 应是新版本
            res = svc.answer_custom(sess["session_id"], ids[0], "B")
            self.assertFalse(res["correct"])
            items = wb.list(limit=50)
            self.assertEqual(len(items), 1)
            self.assertEqual(items[0]["context"], new_ctx)
            self.assertEqual(len(items[0]["context"].split("\n")), 3)
        finally:
            db.close()
            import os
            try:
                os.unlink(path)
            except OSError:
                pass


class TestExamBankOptionIntegrity(unittest.TestCase):
    """真题库选项键完整性：必须从 A 连续编号且按字母序（防止乱序/杂质键错位显示）。"""

    def test_exam_bank_options_are_contiguous_and_sorted(self):
        import json
        from pathlib import Path
        data = json.loads(Path("app/data/exam_bank.json").read_text(encoding="utf-8"))
        checked = 0
        for paper in data:
            for sec in paper.get("sections", []):
                for q in sec.get("questions", []):
                    opts = q.get("options") or {}
                    if not opts:
                        continue
                    keys = list(opts.keys())
                    checked += 1
                    # 连续 A..N
                    expected = [chr(ord("A") + i) for i in range(len(keys))]
                    self.assertEqual(keys, expected,
                                     msg=f"{paper.get('year')} {paper.get('province')} {sec.get('type')} 选项键异常: {keys}")
        self.assertGreater(checked, 100)

    def test_exam_answer_never_points_to_missing_option(self):
        import json
        from pathlib import Path
        data = json.loads(Path("app/data/exam_bank.json").read_text(encoding="utf-8"))
        bad = []
        for paper in data:
            for sec in paper.get("sections", []):
                for q in sec.get("questions", []):
                    opts = q.get("options") or {}
                    if not opts:
                        continue
                    ans = (q.get("answer") or q.get("correct_answer") or "").strip().upper()
                    if ans and ans not in opts:
                        bad.append((paper.get("year"), paper.get("province"), sec.get("type"),
                                    q.get("question", "")[:40], ans))
        self.assertEqual(bad, [])


class TestCustomUnanswerableBlock(unittest.TestCase):
    """无答案选择题拦截(881 道坑): 有选项但 correct_answer 空的题无法判题,
    选中任何项都判错并污染错题本 —— 必须拦截/剔除而非放行。"""

    def _db(self):
        import tempfile
        from app.db import VocabDB
        tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        tmp.close()
        return VocabDB(tmp.name), tmp.name

    def _cleanup(self, db, path):
        db.close()
        try:
            import os
            os.unlink(path)
        except OSError:
            pass

    def test_sets_report_no_ans_only_for_choice_without_answer(self):
        db, path = self._db()
        try:
            db.add_custom_questions([
                {"question": "C1", "options": {"A": "a", "B": "b"}, "correct_answer": "", "category": "自建", "source": "套A"},
                {"question": "C2", "options": {"A": "a", "B": "b"}, "correct_answer": "A", "category": "自建", "source": "套A"},
                # 无选项自评题(翻译)不需要答案 → 不计入 no_ans
                {"question": "T1", "category": "自建", "source": "套A"},
            ])
            sets = db.custom_sets()
            self.assertEqual(len(sets), 1)
            self.assertEqual(sets[0]["count"], 3)
            self.assertEqual(sets[0]["with_ans"], 1)
            self.assertEqual(sets[0]["no_ans"], 1)  # 只算 C1,不算 T1
        finally:
            self._cleanup(db, path)

    def test_sourced_session_blocked_when_choice_without_answer(self):
        db, path = self._db()
        try:
            db.add_custom_questions([
                {"question": "C1", "options": {"A": "a", "B": "b"}, "correct_answer": "", "category": "自建", "source": "作业1"},
                {"question": "C2", "options": {"A": "a", "B": "b"}, "correct_answer": "A", "category": "自建", "source": "作业1"},
            ])
            svc = PracticeService(db=db)
            with self.assertRaises(ValueError) as cm:
                svc.start_custom(source="作业1")
            self.assertIn("未导入答案", str(cm.exception))
        finally:
            self._cleanup(db, path)

    def test_random_session_skips_choice_without_answer(self):
        db, path = self._db()
        try:
            db.add_custom_questions([
                {"question": "C-no-ans", "options": {"A": "a", "B": "b"}, "correct_answer": "", "category": "自建"},
                {"question": "C-ok", "options": {"A": "a", "B": "b"}, "correct_answer": "A", "category": "自建"},
                {"question": "T-ok", "category": "自建"},  # 自评题保留
            ])
            svc = PracticeService(db=db)
            sess = svc.start_custom(count=10)
            qs = [q["question"] for q in sess["questions"]]
            # 无答案选择题被剔除,其余可练
            self.assertIn("C-ok", qs)
            self.assertNotIn("C-no-ans", qs)
        finally:
            self._cleanup(db, path)

    def test_random_session_all_blocked_raises(self):
        db, path = self._db()
        try:
            db.add_custom_questions([
                {"question": "C1", "options": {"A": "a", "B": "b"}, "correct_answer": "", "category": "自建"},
                {"question": "C2", "options": {"A": "a", "B": "b"}, "correct_answer": "", "category": "自建"},
            ])
            svc = PracticeService(db=db)
            with self.assertRaises(ValueError) as cm:
                svc.start_custom()
            self.assertIn("无法判题", str(cm.exception))
        finally:
            self._cleanup(db, path)

    def test_compose_pool_filters_unanswerable(self):
        db, path = self._db()
        try:
            db.add_custom_questions([
                {"question": "C-no-ans", "options": {"A": "a", "B": "b"}, "correct_answer": "", "category": "自建", "qtype": "choice"},
                {"question": "C-ok", "options": {"A": "a", "B": "b"}, "correct_answer": "A", "category": "自建", "qtype": "choice"},
            ])
            svc = PracticeService(db=db)
            pool = db.custom_compose(qtypes=["choice"], limit=10)
            sess = svc.start_custom_from_items(pool)
            qs = [q["question"] for q in sess["questions"]]
            self.assertNotIn("C-no-ans", qs)
            self.assertIn("C-ok", qs)
        finally:
            self._cleanup(db, path)

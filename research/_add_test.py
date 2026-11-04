# -*- coding: utf-8 -*-
p = r'backend/tests/test_practice.py'
t = open(p, encoding='utf-8').read()
anchor = "# ---------- ADHD 化新增 ----------"
new_tests = '''    def test_zj_full_papers_coverage(self):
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

# ---------- ADHD 化新增 ----------'''
assert anchor in t
t = t.replace(anchor, new_tests, 1)
open(p, 'w', encoding='utf-8').write(t)
print('tests added')

# -*- coding: utf-8 -*-
p = r'backend/tests/test_practice.py'
t = open(p, encoding='utf-8').read()
anchor = "    def test_zj_full_banked_session(self):"
new = '''    def test_zj_banked_wrong_answer_goes_wrongbook(self):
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

''' + anchor
assert anchor in t
t = t.replace(anchor, new, 1)
open(p, 'w', encoding='utf-8').write(t)
print('test added')

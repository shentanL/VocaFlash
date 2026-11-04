p = r'backend/tests/test_practice.py'
t = open(p, encoding='utf-8').read()
old = '''    def test_exam_cloze_session(self):
        exam = self._exam_with("cloze")
        if exam is None:
            self.skipTest("真题无完形节")
        sess = self.svc.start_exam(exam["source"], section_type="cloze")
        self.assertTrue(sess["passage"])
        self.assertGreater(len(sess["options"]), 5)  # 15选10 选项池
        self.assertGreater(len(sess["questions"]), 5)'''
new = '''    def test_exam_cloze_session(self):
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
        self.assertIn(sess["format"], ("choice", "banked"))'''
assert old in t
t = t.replace(old, new)
open(p, 'w', encoding='utf-8').write(t)
print('test patched')

# -*- coding: utf-8 -*-
p = r'backend/tests/test_wrongbank.py'
t = open(p, encoding='utf-8').read()
anchor = "    def test_list_filter_and_delete(self):"
new = '''    def test_context_saved_and_returned(self):
        """大题干（原文/材料）随错题入库并返回，供前端展示题目原文。"""
        ctx = "Passage: Coffee is a miracle drink. It may prevent skin cancer."
        a = self.svc.add_auto("What is coffee?", {"A": "x", "B": "y"}, "A", "B",
                              "解析", "真题阅读", context=ctx)
        self.assertEqual(a["context"], ctx)
        got = self.svc.get(a["id"])
        self.assertEqual(got["context"], ctx)
        # 重复错题更新 context
        ctx2 = "Passage: Coffee is great. New text here."
        b = self.svc.add_auto("What is coffee?", {"A": "x", "B": "y"}, "A", "B",
                              "", "真题阅读", context=ctx2)
        self.assertEqual(b["context"], ctx2)
        # 列表也带 context
        lst = self.svc.list()
        self.assertTrue(any(x["context"] == ctx2 for x in lst))

    def test_photo_batch_context(self):
        items = [
            {"question": "Q1?", "options": {"A": "a", "B": "b"}, "correct_answer": "A",
             "context": "Material: shared passage"},
            {"question": "Q2?", "options": {"A": "c", "B": "d"}, "correct_answer": "B",
             "context": "Material: shared passage"},
        ]
        saved = self.svc.add_batch(items, "uploads/wrongs/x.jpg")
        self.assertEqual(len(saved), 2)
        self.assertTrue(all(x["context"] == "Material: shared passage" for x in saved))

''' + anchor
assert anchor in t
t = t.replace(anchor, new, 1)
open(p, 'w', encoding='utf-8').write(t)
print('ctx tests added')

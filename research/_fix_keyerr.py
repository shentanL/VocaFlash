# -*- coding: utf-8 -*-
p = r'backend/app/core/practice.py'
t = open(p, encoding='utf-8').read()
old = '''            if self._wrong is not None:
                self._wrong.add_auto(
                    question=q["question"], options=q.get("options", {}),
                    correct_answer=q.get("answer", ""), user_answer=your_answer,
                    source_desc="真题练习·翻译写作")'''
new = '''            if self._wrong is not None:
                self._wrong.add_auto(
                    question=q.get("question") or f"第 {q.get('no', '?')} 空",
                    options=q.get("options", {}),
                    correct_answer=q.get("answer", ""), user_answer=your_answer,
                    source_desc="真题练习·翻译写作")'''
assert old in t
t = t.replace(old, new)
open(p, 'w', encoding='utf-8').write(t)
print('fixed')

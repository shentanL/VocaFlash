# -*- coding: utf-8 -*-
p = r'backend/app/core/practice.py'
t = open(p, encoding='utf-8').read()
# 1) start_exam 会话存 passage 与 section_type/标题
old = '''        sid = self._new_session_id()
        self._sessions[sid] = {"kind": "exam", "questions": pool, "answered": {},
                               "streak": 0, "correct_count": 0, "format": fmt,
                               "section_title": section.get("title", ""),
                               "pool": section_options}'''
new = '''        sid = self._new_session_id()
        self._sessions[sid] = {"kind": "exam", "questions": pool, "answered": {},
                               "streak": 0, "correct_count": 0, "format": fmt,
                               "section_title": section.get("title", ""),
                               "section_passage": section.get("passage", ""),
                               "section_type": section.get("type", ""),
                               "source_desc": exam.get("title", ""),
                               "pool": section_options}'''
assert old in t
t = t.replace(old, new)

# 2) answer_exam 答错时把 context（大题干）传入错题本
old = '''            sess["streak"] = 0
            if self._wrong is not None:
                self._wrong.add_auto(
                    question=q.get("question") or f"第 {q.get('no', '?')} 空",
                    options=q.get("options", {}),
                    correct_answer=q.get("answer", ""), user_answer=your_answer,
                    source_desc="真题练习·翻译写作")'''
new = '''            sess["streak"] = 0
            if self._wrong is not None:
                # context = 大题干（阅读原文/完形短文/翻译材料/写作题目背景），
                # 子题干是本题，复习时两个都看才完整
                context = sess.get("section_passage", "") or ""
                if sess.get("section_type") == "writing" and q.get("outline"):
                    context = (context + "\\n\\n" + q["outline"]) if context else q["outline"]
                self._wrong.add_auto(
                    question=q.get("question") or f"第 {q.get('no', '?')} 空",
                    options=q.get("options", {}),
                    correct_answer=q.get("answer", ""), user_answer=your_answer,
                    source_desc=sess.get("source_desc", "真题练习") or "真题练习",
                    category=sess.get("section_title", "") or sess.get("section_type", ""),
                    context=context)'''
assert old in t
t = t.replace(old, new)
open(p, 'w', encoding='utf-8').write(t)
print('practice patched')

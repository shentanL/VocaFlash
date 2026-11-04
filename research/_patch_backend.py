# -*- coding: utf-8 -*-
import io, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
p = r'backend/app/core/practice.py'
t = open(p, encoding='utf-8').read()

# 1) start_exam: 识别七选五/选词填空为 banked 模式（section 有 options 池），
#    完形为 cloze 模式（整篇 passage + 空格），阅读为 passage 模式。
old = '''        pool = [q for q in section["questions"] if q.get("answer") or not q.get("options")]
        if count:
            pool = pool[:count]
        is_self = bool(pool) and not pool[0].get("options")
        if is_self:
            # 翻译/写作：自评模式（题目 + 参考答案）
            questions = [{"no": q["no"], "question": q.get("question", ""),
                          "type": q.get("type", ""), "chinese": q.get("chinese", ""),
                          "outline": q.get("outline", ""), "answer": q.get("answer", "")}
                         for q in pool]
            fmt = "selfcheck"
        else:
            questions = [{"no": q["no"], "question": q.get("question", ""),
                          "options": q.get("options", {})} for q in pool]
            fmt = "choice"'''
new = '''        pool = [q for q in section["questions"] if q.get("answer") or not q.get("options")]
        if count:
            pool = pool[:count]
        section_options = section.get("options", []) or []
        has_pool = bool(section_options)
        is_self = bool(pool) and not pool[0].get("options") and not has_pool
        if is_self:
            # 翻译/写作：自评模式（题目 + 参考答案）
            questions = [{"no": q["no"], "question": q.get("question", ""),
                          "type": q.get("type", ""), "chinese": q.get("chinese", ""),
                          "outline": q.get("outline", ""), "answer": q.get("answer", "")}
                         for q in pool]
            fmt = "selfcheck"
        elif has_pool:
            # 七选五 / 选词填空：选项池作答（section.options 为字母池）
            questions = [{"no": q["no"], "question": f"第 {q['no']} 空",
                          "options": {o["key"]: o.get("text", "") for o in section_options},
                          "answer": q.get("answer", "")} for q in pool]
            fmt = "banked"
        else:
            questions = [{"no": q["no"], "question": q.get("question", ""),
                          "options": q.get("options", {})} for q in pool]
            fmt = "choice"'''
assert old in t
t = t.replace(old, new)

# 2) 会话里存 format 供 answer_exam 判断
old2 = '''        self._sessions[sid] = {"kind": "exam", "questions": pool, "answered": {},
                               "streak": 0, "correct_count": 0, "format": fmt}'''
new2 = '''        self._sessions[sid] = {"kind": "exam", "questions": pool, "answered": {},
                               "streak": 0, "correct_count": 0, "format": fmt,
                               "section_title": section.get("title", "")}'''
assert old2 in t
t = t.replace(old2, new2)

# 3) answer_exam: banked 模式直接比对选项字母；choice/自评逻辑保持不变
old3 = '''        if q.get("options"):
            # 选择题模式
            if choice not in q["options"]:
                raise ValueError(f"非法选项: {choice}")
            correct = choice == q["answer"]
            your_answer = choice
            sess["answered"][question_no] = choice'''
new3 = '''        if sess.get("format") == "banked":
            # 七选五 / 选词填空：从选项池选择（choice 即字母）
            if not choice or choice not in {o["key"] for o in (sess.get("pool") or [])}:
                raise ValueError(f"请从选项池中选择: {choice}")
            correct = choice == q["answer"]
            your_answer = choice
            sess["answered"][question_no] = choice
        elif q.get("options"):
            # 选择题模式
            if choice not in q["options"]:
                raise ValueError(f"非法选项: {choice}")
            correct = choice == q["answer"]
            your_answer = choice
            sess["answered"][question_no] = choice'''
assert old3 in t
t = t.replace(old3, new3)

# 4) 会话存 pool 供 answer_exam 校验
old4 = '''        self._sessions[sid] = {"kind": "exam", "questions": pool, "answered": {},
                               "streak": 0, "correct_count": 0, "format": fmt,
                               "section_title": section.get("title", "")}'''
new4 = '''        self._sessions[sid] = {"kind": "exam", "questions": pool, "answered": {},
                               "streak": 0, "correct_count": 0, "format": fmt,
                               "section_title": section.get("title", ""),
                               "pool": section_options}'''
assert old4 in t
t = t.replace(old4, new4)

open(p, 'w', encoding='utf-8').write(t)
print('backend patched')

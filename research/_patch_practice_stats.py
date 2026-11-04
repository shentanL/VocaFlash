# -*- coding: utf-8 -*-
p = r'backend/app/core/practice.py'
t = open(p, encoding='utf-8').read()
# answer_exam：答完后落库 practice_stats
old = '''        self._persist(session_id)
        answered = len(sess["answered"])
        total = len(sess["questions"])
        done = answered >= total
        res = {
            "correct": correct,
            "your_answer": your_answer,
            "correct_answer": q.get("answer", ""),
            "streak": sess["streak"],
            "encouragement": _encourage(sess["streak"], correct),
            "progress": {"answered": answered, "total": total},
            "done": done,
        }
        if done:
            res["summary"] = self._summary(sess)
            self._delete(session_id)
        return res'''
new = '''        # 真题作答落库（量化通关数据源）
        if self._db is not None:
            try:
                qtype = sess.get("section_type", "") or ""
                if sess.get("format") == "selfcheck":
                    self._db.record_selfcheck(qtype or "translation")
                else:
                    self._db.record_practice_answer(qtype or "reading", correct)
            except Exception:
                pass
        self._persist(session_id)
        answered = len(sess["answered"])
        total = len(sess["questions"])
        done = answered >= total
        res = {
            "correct": correct,
            "your_answer": your_answer,
            "correct_answer": q.get("answer", ""),
            "streak": sess["streak"],
            "encouragement": _encourage(sess["streak"], correct),
            "progress": {"answered": answered, "total": total},
            "done": done,
        }
        if done:
            res["summary"] = self._summary(sess)
            self._delete(session_id)
        return res'''
assert old in t
t = t.replace(old, new)
open(p, 'w', encoding='utf-8').write(t)
print('practice stats logged')

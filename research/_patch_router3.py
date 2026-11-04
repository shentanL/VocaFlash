# -*- coding: utf-8 -*-
p = r'backend/app/routers/wrongs.py'
t = open(p, encoding='utf-8').read()
old = '''        item = {"no": q.get("no"), "question": q["question"], "options": q["options"],
                "marked_answers": q.get("marked_answers") or [],
                "match": question_parser.match_bank(q["question"])}'''
new = '''        item = {"no": q.get("no"), "question": q["question"], "options": q["options"],
                "marked_answers": q.get("marked_answers") or [],
                "context": q.get("context") or "",
                "match": question_parser.match_bank(q["question"])}'''
assert old in t
t = t.replace(old, new)
open(p, 'w', encoding='utf-8').write(t)
print('router3 patched')

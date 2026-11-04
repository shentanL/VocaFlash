# -*- coding: utf-8 -*-
p = r'backend/scripts/validate_exam_bank.py'
t = open(p, encoding='utf-8').read()
old = '''    reads = sum(1 for t in types if t == "reading" and "完形" not in secs[i].get("title",""))
    cloze = sum(1 for s in secs if "七选五" in s.get("title","") or "选词" in s.get("title","") or "完形" in s.get("title",""))'''
new = '''    reads = sum(1 for s in secs if s["type"] == "reading" and "完形" not in s.get("title",""))
    cloze = sum(1 for s in secs if "七选五" in s.get("title","") or "选词" in s.get("title","") or "完形" in s.get("title",""))'''
assert old in t
t = t.replace(old, new)
open(p,'w',encoding='utf-8').write(t)
print('ok')

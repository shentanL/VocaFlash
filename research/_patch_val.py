# -*- coding: utf-8 -*-
p = r'backend/scripts/validate_exam_bank.py'
t = open(p, encoding='utf-8').read()
old = '''    reads = sum(1 for t in types if t == "reading")
    cloze = sum(1 for t in types if t == "cloze")
    if reads < 4: errors.append(f"{e['source']}: 阅读篇数 {reads} < 4")
    if cloze < 3: errors.append(f"{e['source']}: cloze 节 {cloze} < 3")'''
new = '''    reads = sum(1 for t in types if t == "reading" and "完形" not in secs[i].get("title",""))
    cloze = sum(1 for s in secs if "七选五" in s.get("title","") or "选词" in s.get("title","") or "完形" in s.get("title",""))
    if reads < 4: errors.append(f"{e['source']}: 阅读篇数 {reads} < 4")
    if cloze < 3: errors.append(f"{e['source']}: cloze 节 {cloze} < 3")'''
assert old in t
t = t.replace(old, new)
open(p,'w',encoding='utf-8').write(t)
print('val patched')

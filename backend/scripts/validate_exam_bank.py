# -*- coding: utf-8 -*-
"""校验 exam_bank.json：
1. 浙江完整卷每卷题型全覆盖（阅读4+七选五+选词+完形+篇章问答+翻译+写作）
2. 题号连续 1-71 无缺无重
3. 阅读/完形每题 4 个选项、answer 合法
4. 七选五/选词填空 options 池 7/15 个、answer 在池内
"""
import json, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

bank = json.load(open('backend/app/data/exam_bank.json', encoding='utf-8'))
errors = []
full_zj = [e for e in bank if '完整卷' in e.get('source','')]
print(f"浙江完整卷 {len(full_zj)} 套")

TYPE_COVER = {"reading": 4, "cloze": 3, "saq": 1, "translation": 1, "writing": 1}

for e in full_zj:
    secs = e["sections"]
    types = [s["type"] for s in secs]
    # 覆盖检查
    reads = sum(1 for s in secs if s["type"] == "reading" and "完形" not in s.get("title",""))
    cloze = sum(1 for s in secs if "七选五" in s.get("title","") or "选词" in s.get("title","") or "完形" in s.get("title",""))
    if reads < 4: errors.append(f"{e['source']}: 阅读篇数 {reads} < 4")
    if cloze < 3: errors.append(f"{e['source']}: cloze 节 {cloze} < 3")
    for need in ("saq", "translation", "writing"):
        if need not in types: errors.append(f"{e['source']}: 缺 {need}")
    # 题号连续
    nos = []
    for s in secs:
        for q in s.get("questions", []):
            nos.append(q["no"])
    nos_sorted = sorted(nos)
    if nos_sorted != list(range(1, 72)):
        missing = [n for n in range(1,72) if n not in nos]
        dup = [n for n in set(nos) if nos.count(n) > 1]
        if missing: errors.append(f"{e['source']}: 缺题号 {missing}")
        if dup: errors.append(f"{e['source']}: 重复题号 {dup}")
    # 每节选项/答案合法性
    for s in secs:
        qs = s.get("questions", [])
        if s["type"] == "reading" or "完形" in s.get("title",""):
            for q in qs:
                opts = q.get("options") or {}
                if len(opts) != 4: errors.append(f"{e['source']} 题{q['no']}: 选项数 {len(opts)} != 4")
                if q.get("answer") not in opts: errors.append(f"{e['source']} 题{q['no']}: answer 不在选项内")
        if s["type"] == "cloze" and "七选五" in s.get("title",""):
            keys = [o["key"] for o in s.get("options",[])]
            if len(keys) != 7: errors.append(f"{e['source']} 七选五: 选项池 {len(keys)} != 7")
            for q in qs:
                if q.get("answer") not in keys: errors.append(f"{e['source']} 七选五题{q['no']}: answer 不在池内")
        if s["type"] == "cloze" and "选词" in s.get("title",""):
            keys = [o["key"] for o in s.get("options",[])]
            if len(keys) != 15: errors.append(f"{e['source']} 选词: 选项池 {len(keys)} != 15")
            for q in qs:
                if q.get("answer") not in keys: errors.append(f"{e['source']} 选词题{q['no']}: answer 不在池内")
        if s["type"] == "saq":
            for q in qs:
                if not q.get("answer"): errors.append(f"{e['source']} SAQ题{q['no']}: 无答案")
        if s["type"] == "translation":
            for q in qs:
                if not q.get("answer"): errors.append(f"{e['source']} 翻译题{q['no']}: 无答案")

if errors:
    print(f"发现 {len(errors)} 个问题:")
    for x in errors: print("  -", x)
    sys.exit(1)
print("全部浙江完整卷校验通过 ✔")

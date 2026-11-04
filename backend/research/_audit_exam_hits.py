# -*- coding: utf-8 -*-
import json, io, re, sys
sys.stdout.reconfigure(encoding="utf-8")
# 收集所有浙江真题文本
texts = []
for name in ["exam_bank.json", "exam_2024_zj_full.json", "exam_2025_zj_full.json", "exam_full_zj.json"]:
    try:
        d = json.load(io.open(r"app\data\%s" % name, encoding="utf-8"))
    except Exception as e:
        print(name, "skip", e); continue
    def walk(o):
        if isinstance(o, str): texts.append(o)
        elif isinstance(o, dict):
            for v in o.values(): walk(v)
        elif isinstance(o, list):
            for v in o: walk(v)
    walk(d)
    print(name, "loaded")
joined = "\n".join(texts)
low = joined.lower()
print("真题文本总字符:", len(low))

irr = json.load(io.open(r"app\data\zsb_irregular.json", encoding="utf-8"))
print("\n=== 必背变形在浙江真题中的出现次数（按条目）===")
rows = []
for it in irr:
    en = it.get("en","")
    # 提取所有词形
    forms = re.findall(r"[A-Za-z]+(?:'s)?", en)
    forms = [f.lower() for f in forms if len(f) >= 3]
    cnt = 0
    for f in forms:
        cnt += len(re.findall(r"\b" + re.escape(f) + r"\b", low))
    rows.append((cnt, it.get("group",""), en, it.get("zh","")))
rows.sort(reverse=True)
total_hit = sum(1 for r in rows if r[0] > 0)
print("93 条中在真题文本出现过的:", total_hit)
for cnt, g, en, zh in rows[:40]:
    print(f"{cnt:>4}  [{g}] {en}  {zh}")
print("\n--- 真题中出现的 0 次(冷门) ---")
for cnt, g, en, zh in rows:
    if cnt == 0:
        print(f"  0  [{g}] {en}  {zh}")

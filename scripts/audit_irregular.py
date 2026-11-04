# -*- coding: utf-8 -*-
import json, re, sys, collections
sys.stdout.reconfigure(encoding="utf-8")

exam_files = ["exam_bank.json","exam_2024_zj_full.json","exam_2025_zj_full.json","exam_full_zj.json"]
texts = []
for fn in exam_files:
    with open("backend/app/data/"+fn, encoding="utf-8") as f:
        d = json.load(f)
    texts.append(json.dumps(d, ensure_ascii=False))
full = "\n".join(texts)
print("真题总字符数:", len(full))

def count_hits(forms):
    total = 0
    for w in forms:
        total += len(re.findall(r"\b"+re.escape(w)+r"\b", full.lower()))
    return total

with open("backend/app/data/zsb_irregular.json", encoding="utf-8") as f:
    cur = json.load(f)

print("\n===== 当前 93 条命中统计 =====")
rows = []
for item in cur:
    forms = re.findall(r"[A-Za-z]+(?:'s)?", item["en"])
    forms = [w.lower().strip("'") for w in forms if w.lower().strip("'")]
    hit = count_hits(forms)
    rows.append((hit, item["group"], item["en"], item["zh"], forms))
rows.sort(reverse=True)
for hit, g, en, zh, forms in rows:
    print(f"{hit:6d}  [{g}] {en}  ({zh})")
zero = [r for r in rows if r[0]==0]
low = [r for r in rows if 0 < r[0] < 5]
print(f"\n0命中: {len(zero)} 条  -> {[r[2] for r in zero]}")
print(f"低命中(<5): {len(low)} 条 -> {[r[2] for r in low]}")

# -*- coding: utf-8 -*-
"""迁移 78 条「复杂介词」到新「复杂介词」类(教材级口径: 多词介词整体接宾语)。"""
import json, re
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "app" / "data"

audit = json.loads((DATA / "phrase_cat_audit.json").read_text(encoding="utf-8"))
cplx = set()
for k, c in audit.items():
    kk = re.sub(r"[（(].*?[)）]", "", k).strip()
    if c == "复杂介词":
        cplx.add(kk)

z = json.loads((DATA / "zsb_phrases.json").read_text(encoding="utf-8"))
n = 0
for it in z:
    if it["phrase"] in cplx:
        it["cat"] = "复杂介词"
        n += 1
json.dump(z, open(DATA / "zsb_phrases.json", "w", encoding="utf-8"), ensure_ascii=False)
print(f"zsb_phrases 迁移复杂介词 {n} 条")

core = json.loads((DATA / "phrase_core500.json").read_text(encoding="utf-8"))
for it in core:
    if it["phrase"] in cplx:
        it["cat"] = "复杂介词"
json.dump(core, open(DATA / "phrase_core500.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

detail = json.loads((DATA / "phrase_detail.json").read_text(encoding="utf-8"))
for ph, v in detail.items():
    if ph in cplx:
        v["cat"] = "复杂介词"
json.dump(detail, open(DATA / "phrase_detail.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

print("最终分类:", dict(Counter(it["cat"] for it in z)))

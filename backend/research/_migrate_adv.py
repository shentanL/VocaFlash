# -*- coding: utf-8 -*-
"""把 154 条「副词短语」从「介词短语」类迁移到新「副词短语」类(修正分类标签, 不动清单/例句)。"""
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "app" / "data"

cat_adv = json.loads((DATA / "phrase_cat_adv.json").read_text(encoding="utf-8"))
adv = set(p for p, c in cat_adv.items() if c == "副词短语")
print(f"迁移副词短语 {len(adv)} 条")

# 1) zsb_phrases.json
z = json.loads((DATA / "zsb_phrases.json").read_text(encoding="utf-8"))
n = 0
for it in z:
    if it["phrase"] in adv and it["cat"] == "介词短语":
        it["cat"] = "副词短语"
        n += 1
json.dump(z, open(DATA / "zsb_phrases.json", "w", encoding="utf-8"), ensure_ascii=False)
print(f"  zsb_phrases: 迁移 {n} 条")

# 2) phrase_core500.json
core = json.loads((DATA / "phrase_core500.json").read_text(encoding="utf-8"))
for it in core:
    if it["phrase"] in adv:
        it["cat"] = "副词短语"
json.dump(core, open(DATA / "phrase_core500.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# 3) phrase_detail.json
detail = json.loads((DATA / "phrase_detail.json").read_text(encoding="utf-8"))
for ph, v in detail.items():
    if ph in adv:
        v["cat"] = "副词短语"
json.dump(detail, open(DATA / "phrase_detail.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# 校验
from collections import Counter
print("迁移后 zsb_phrases 分类:", dict(Counter(it["cat"] for it in z)))

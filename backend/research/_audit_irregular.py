# -*- coding: utf-8 -*-
import json, io, sys
sys.stdout.reconfigure(encoding="utf-8")
d = json.load(io.open(r"app\data\zsb_irregular.json", encoding="utf-8"))
print("keys:", list(d.keys()) if isinstance(d, dict) else type(d))
items = d.get("irregular", d) if isinstance(d, dict) else d
print("total:", len(items))
# 分类统计
from collections import Counter
cats = Counter(it.get("cat","") for it in items)
print("cats:", dict(cats))
for it in items[:30]:
    print(json.dumps(it, ensure_ascii=False))

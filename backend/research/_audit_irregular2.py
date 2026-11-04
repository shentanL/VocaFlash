# -*- coding: utf-8 -*-
import json, io, sys
from collections import Counter
sys.stdout.reconfigure(encoding="utf-8")
d = json.load(io.open(r"app\data\zsb_irregular.json", encoding="utf-8"))
groups = Counter(it.get("group","") for it in d)
print("groups:", dict(groups))
# 打印每组条目
for g in groups:
    print("\n=====", g, "=====")
    for it in d:
        if it.get("group") == g:
            print(" -", it.get("en"), "|", it.get("tip",""))

# -*- coding: utf-8 -*-
import sys
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"app")
from vocab_features import tier_of
from core.study import CAMP_COUNTS
import json, io

d = json.load(io.open(r"app\data\vocab_zhuanshengben.json", encoding="utf-8"))
items = d if isinstance(d, list) else d.get("words", [])
core = [w["word"] for w in items if isinstance(w, dict) and len(w.get("word",""))>=3 and w["word"].isalpha() and not w["word"].isupper() and tier_of(w["word"])=="core"]
core.sort(key=lambda w:(len(w),w))
print("core words:", len(core))
total = len(core)
ok = True
for lv, count in enumerate(CAMP_COUNTS, 1):
    start = int((lv-1)/len(CAMP_COUNTS)*max(0,total-count))
    seg = core[start:start+count]
    tiers = {tier_of(w) for w in seg}
    if tiers != {"core"}: ok = False
    print(f"L{lv}: {count}词 start={start} 例: {seg[:3]}")
print("all core:", ok)

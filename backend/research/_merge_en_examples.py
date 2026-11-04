# -*- coding: utf-8 -*-
"""合并两个 GitHub phrasal verbs 源的英文例句 → app/data/phrase_en_examples.json"""
import json, os

LB = os.path.join(os.environ["LOCALAPPDATA"], "Temp", "pv_verbs.json")
WE = os.path.join(os.environ["LOCALAPPDATA"], "Temp", "wew_pv.json")

merged = {}

# little-brother: [{"verb","prep","examples":[...]}]
lb = json.load(open(LB, encoding="utf-8"))
for x in lb:
    ph = (x["verb"] + " " + x.get("prep", "")).strip().lower()
    if not ph:
        continue
    merged.setdefault(ph, [])
    for e in x.get("examples", []):
        if e and e not in merged[ph]:
            merged[ph].append(e)

# WithEnglishWeCan: {phrase: {"examples":[...]}}
we = json.load(open(WE, encoding="utf-8"))
for ph, v in we.items():
    ph = ph.strip().lower()
    merged.setdefault(ph, [])
    for e in v.get("examples", []):
        if e and e not in merged[ph]:
            merged[ph].append(e)

# 只保留有例句的
merged = {k: v for k, v in merged.items() if v}

out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "app", "data", "phrase_en_examples.json")
json.dump(merged, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("英文例句短语数:", len(merged))
print("总例句数:", sum(len(v) for v in merged.values()))

# -*- coding: utf-8 -*-
import json, io, sys
sys.stdout.reconfigure(encoding="utf-8")
d = json.load(io.open(r"app\data\grammar_tutorials.json", encoding="utf-8"))
t = d["tutorials"][0]
teach = t["teach"]
print("=== tutorial 1:", t["title"])
print("hook:", json.dumps(teach.get("hook"), ensure_ascii=False)[:300])
print("model:", json.dumps(teach.get("model"), ensure_ascii=False)[:400])
print("micro[0]:", json.dumps(teach["micro"][0], ensure_ascii=False)[:600])
print("produce[0]:", json.dumps(teach["produce"][0], ensure_ascii=False)[:300])
print("wrap:", json.dumps(teach.get("wrap"), ensure_ascii=False)[:300])
# 统计各篇 micro 数量、example 数量、follow 数量
print("\n=== 28 篇统计 ===")
for t in d["tutorials"]:
    teach = t.get("teach") or {}
    micros = teach.get("micro", [])
    ex = sum(len(m.get("examples", [])) for m in micros)
    fl = sum(1 for m in micros if m.get("follow"))
    print(f"id={t['id']:>2} {t['title'][:22]} micro={len(micros)} ex={ex} follow={fl} produce={len(teach.get('produce', []))}")

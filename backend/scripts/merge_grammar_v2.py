# -*- coding: utf-8 -*-
"""合并 grammar_v2 片段 → app/data/grammar_tutorials.json（含校验 + 统计）。"""
import json, re, sys
from pathlib import Path

SRC = Path(__file__).resolve().parent / "tmp" / "grammar_v2"
OUT = Path(__file__).resolve().parent.parent / "app" / "data" / "grammar_tutorials.json"

REQ = ["id", "title", "category", "level", "est_minutes", "tags", "content",
       "source", "cefr", "formula", "sections", "pitfalls", "mistakes", "selfcheck"]

def load_frag(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))

def check(t, path):
    errs = []
    for k in REQ:
        if k not in t:
            errs.append(f"缺少字段 {k}")
    if errs:
        return errs
    if not isinstance(t["sections"], list) or len(t["sections"]) < 4:
        errs.append("sections 少于 4 节")
    for si, s in enumerate(t["sections"]):
        if not s.get("t") or not s.get("rule"):
            errs.append(f"sections[{si}] 缺 t/rule")
        if not isinstance(s.get("examples"), list) or len(s["examples"]) < 2:
            errs.append(f"sections[{si}] 例句少于 2")
        for e in s["examples"]:
            if not e.get("en") or not e.get("cn"):
                errs.append(f"sections[{si}] 例句缺 en/cn")
    if len(t["content"]) < 900:
        errs.append(f"content 过短({len(t['content'])})")
    if len(t["pitfalls"]) < 3:
        errs.append("pitfalls 少于 3")
    if len(t["mistakes"]) < 3:
        errs.append("mistakes 少于 3")
    if len(t["selfcheck"]) < 4:
        errs.append("selfcheck 少于 4")
    return errs

def main():
    frags = sorted(SRC.glob("tut_*.json"), key=lambda p: int(re.search(r"(\d+)", p.name).group(1)))
    if not frags:
        print("没有片段文件"); sys.exit(1)
    tuts, problems = [], []
    for p in frags:
        t = load_frag(p)
        errs = check(t, p)
        if errs:
            problems.append((p.name, errs))
            continue
        tuts.append(t)
    if problems:
        for name, errs in problems:
            print(f"!! {name}: {errs}")
        sys.exit(2)
    tuts.sort(key=lambda t: t["id"])
    ids = [t["id"] for t in tuts]
    if len(set(ids)) != len(ids):
        print("重复 id"); sys.exit(3)
    data = {"version": 3, "tutorials": tuts}
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    tot = sum(len(t["content"]) for t in tuts)
    tot_ex = sum(sum(len(s["examples"]) for s in t["sections"]) for t in tuts)
    print(f"OK: {len(tuts)} 篇教程, content 共 {tot} 字, 例句共 {tot_ex} 条, pitfalls/mistakes/selfcheck 各 "
          f"{sum(len(t['pitfalls']) for t in tuts)}/{sum(len(t['mistakes']) for t in tuts)}/{sum(len(t['selfcheck']) for t in tuts)}")
    print(f"写出: {OUT}")

if __name__ == "__main__":
    main()

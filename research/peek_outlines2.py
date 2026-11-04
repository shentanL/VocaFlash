# -*- coding: utf-8 -*-
import json, io, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
d = json.load(open(r"backend/app/data/exam_bank.json", encoding="utf-8"))
for paper in d:
    for sec in paper.get("sections", []):
        if sec.get("type") != "writing":
            continue
        for q in sec.get("questions", []):
            o = q.get("outline", "") or ""
            print(repr(o[:400]))
            print("---")

# -*- coding: utf-8 -*-
import json, io, sys
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"app")
from core.tutorial import build_coach_lesson
d = json.load(io.open(r"app\data\grammar_tutorials.json", encoding="utf-8"))
n_meta = 0; n_empty = 0
for t in d["tutorials"]:
    for c in build_coach_lesson(t):
        if c["type"] == "follow":
            meta = c.get("meta") or {}
            n_meta += len(meta)
            for k, v in meta.items():
                if not v.get("tag") and not v.get("why"):
                    n_empty += 1
            if c["id"] if False else (c["q"].startswith("The doctor")):
                print("Q:", c["q"])
                print("options:", c["options"])
                print("meta:", json.dumps(meta, ensure_ascii=False, indent=1))
                break
    else:
        continue
    break
print("follows meta:", n_meta, "empty(答案项):", n_empty)

# -*- coding: utf-8 -*-
import json, io, sys
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"app")
from core.tutorial import build_coach_lesson
d = json.load(io.open(r"app\data\grammar_tutorials.json", encoding="utf-8"))
for t in d["tutorials"]:
    for c in build_coach_lesson(t):
        if c["type"] == "follow" and c["q"].startswith("The doctor"):
            print(json.dumps(c.get("meta"), ensure_ascii=False, indent=1))
            break

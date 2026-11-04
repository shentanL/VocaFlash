# -*- coding: utf-8 -*-
import sys, time
sys.path.insert(0, "backend")
from app.core.ocr import OCRService
from app.core import question_parser

img = r"research/user_12q.jpg"
svc = OCRService()
r = svc.recognize(img)
uls = OCRService.detect_underlines(img)
print("underlines", len(uls))
for u in uls:
    print("  ul", u)
lines = OCRService.filter_noise(r.get("lines", []), uls)
print("lines", len(r.get("lines", [])), "->", len(lines))
for l in lines:
    if len(l["text"]) < 5:
        print("  kept short:", l["text"], l["x1"], l["x2"], l["y1"], l["y2"])
qs = question_parser.split_questions_geo(lines)
print("questions", len(qs))
for i, q in enumerate(qs, 1):
    bbox = q.get("bbox")
    uln = sum(1 for u in uls if bbox and bbox["y1"]-8 <= (u["y1"]+u["y2"])/2 <= bbox["y2"]+8 and u["x2"] > bbox["x1"]-20 and u["x1"] < bbox["x2"]+20)
    print(f"  Q{i} no={q.get('no')} marked={q.get('marked_answers')} ul={uln}")
    print("     stem:", q["question"])

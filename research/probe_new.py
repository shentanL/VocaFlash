# -*- coding: utf-8 -*-
import sys, time, json
sys.path.insert(0, "backend")
from app.core.ocr import OCRService
from app.core import question_parser

img = r"research/user_12q.jpg"
svc = OCRService()
t0 = time.time()
r = svc.recognize(img)
print("OCR time", round(time.time()-t0,2), "conf", r.get("confidence"), "nlines", len(r.get("lines", [])))

t1 = time.time()
uls = OCRService.detect_underlines(img)
print("underlines", len(uls), "time", round(time.time()-t1,2))
for u in uls[:40]:
    print("  ul", u)

lines = r.get("lines", [])
lines2 = OCRService.filter_underline_noise(lines, uls)
print("filtered", len(lines), "->", len(lines2))

qs = question_parser.split_questions_geo(lines2)
print("questions", len(qs))
for i, q in enumerate(qs, 1):
    bbox = q.get("bbox")
    uln = sum(1 for u in uls if bbox and bbox["y1"]-8 <= (u["y1"]+u["y2"])/2 <= bbox["y2"]+8 and u["x2"] > bbox["x1"]-20 and u["x1"] < bbox["x2"]+20)
    print(f"  Q{i} no={q.get('no')} ul={uln} stem={q['question'][:70]!r}")
    print("     opts", {k: v[:24] for k, v in q["options"].items()})

crops = OCRService.crop_questions(img, [{"no": q.get("no") or i, "bbox": q["bbox"]} for i, q in enumerate(qs, 1) if q.get("bbox")], r"research/crops", "probe")
print("crops", len(crops))
for c in crops[:4]:
    print("  ", c["no"], c["image_path"], c["bbox"])

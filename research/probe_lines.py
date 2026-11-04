# -*- coding: utf-8 -*-
import sys, json
sys.path.insert(0, "backend")
from app.core.ocr import OCRService
r = OCRService().recognize(r"research/user_12q.jpg")
json.dump(r, open(r"research/user_12q_boxes2.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
lines = r["lines"]
for i, l in enumerate(lines):
    print(i, "y=%.0f" % (l["y"] or 0), "x=%.0f" % (l["x"] or 0), "b=(%s,%s,%s,%s)" % (l["x1"], l["y1"], l["x2"], l["y2"]), repr(l["text"]))

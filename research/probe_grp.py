# -*- coding: utf-8 -*-
import sys
sys.path.insert(0, "backend")
from app.core.ocr import OCRService

img = r"research/user_12q.jpg"
svc = OCRService()
# reproduce grouping on raw res
res = svc._get_engine()(img)  # not normalized; but just need boxes order
from app.core.ocr import OCRService as OS
raw = OS._to_result(res, 1.0, 1.0)
lines = raw["lines"]
prev = None
for i, l in enumerate(lines):
    if 600 <= (l["y"] or 0) <= 800:
        gap = (l["y"]-prev["y"]) if prev else None
        print(i, "y=%.1f" % l["y"], "x=%.1f" % l["x"], "gap=%.1f" % gap if gap is not None else "gap=-", repr(l["text"]))
        prev = l

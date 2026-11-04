# -*- coding: utf-8 -*-
import sys
sys.path.insert(0, "backend")
from app.core.ocr import OCRService

img = r"research/user_12q.jpg"
svc = OCRService()
r = svc.recognize(img)
uls = OCRService.detect_underlines(img)
lines = OCRService.filter_noise(r["lines"], uls)
for i, l in enumerate(lines):
    if 620 <= (l["y"] or 0) <= 800:
        print(i, "y=%.1f" % l["y"], "x=%.1f" % l["x"], "b=(%s,%s,%s,%s)" % (l["x1"], l["y1"], l["x2"], l["y2"]), repr(l["text"]))

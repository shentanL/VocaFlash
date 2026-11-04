# -*- coding: utf-8 -*-
import sys
sys.path.insert(0, "backend")
from app.core.ocr import OCRService

img = r"research/user_12q.jpg"
svc = OCRService()
r = svc.recognize(img)
uls = OCRService.detect_underlines(img)
lines = OCRService.filter_noise(r["lines"], uls)
lines = OCRService.insert_underline_marks(lines, uls)
print("---- text with blanks ----")
for l in lines:
    if "____" in l["text"]:
        print(repr(l["text"]))

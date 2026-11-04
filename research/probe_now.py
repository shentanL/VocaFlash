# -*- coding: utf-8 -*-
import sys, inspect
sys.path.insert(0, "backend")
from app.core.ocr import OCRService
img = r"research/user_12q.jpg"
svc = OCRService()
r = svc.recognize(img)
uls = OCRService.detect_underlines(img)
lines = OCRService.filter_noise(r["lines"], uls)
lines = OCRService.insert_underline_marks(lines, uls)
for l in lines[:6]:
    if "____" in l["text"] or l["text"] in ("C)1.", "夯实基础"):
        print(l["text"], l["x1"], l["x2"], l["y1"], l["y2"])
print("---- source check ----")
src = inspect.getsource(OCRService.insert_underline_marks)
print("has single-best:", "best is None" in src, "| numline:", "fullmatch(r\"[\\W\\d_()]*[A-D]?[\\W\\d_()]*\"" in src)

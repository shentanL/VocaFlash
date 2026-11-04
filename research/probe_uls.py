# -*- coding: utf-8 -*-
import sys
sys.path.insert(0, "backend")
from app.core.ocr import OCRService
img = r"research/user_12q.jpg"
uls = OCRService.detect_underlines(img)
print("underlines", len(uls))
for u in uls:
    if u["y1"] < 220:
        print(u)

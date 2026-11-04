# -*- coding: utf-8 -*-
import sys
sys.path.insert(0, "backend")
from app.core.ocr import OCRService as OS
import cv2

svc = OS()
img = OS._load_image(r"research/user_12q.jpg")
base, sx, sy = OS._normalize_img(img)
res = svc._get_engine()(base)
raw = OS._to_result(res, sx, sy)
lines = raw["lines"]
# reproduce grouping
items = sorted(lines, key=lambda l: (l["y"] or 0))
groups = []
for l in items:
    if groups and abs((l["y"] or 0) - groups[-1]["cy"]) <= 18:
        groups[-1]["items"].append(l)
    else:
        groups.append({"cy": l["y"] or 0, "items": [l]})
for g in groups:
    if 640 <= g["cy"] <= 700:
        print("GROUP cy=%.1f" % g["cy"])
        g["items"].sort(key=lambda it: it["x"] or 0)
        for it in g["items"]:
            print("   y=%.1f x=%.1f %r" % (it["y"], it["x"], it["text"]))

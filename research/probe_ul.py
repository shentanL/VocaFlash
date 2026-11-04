# -*- coding: utf-8 -*-
import cv2, numpy as np, json
from rapidocr import RapidOCR

img_path = r"research/user_12q.jpg"
img = cv2.imread(img_path)
print("orig size", img.shape)
# normalize like OCRService
h, w = img.shape[:2]
if w > 2400:
    s = 2200.0/w; img2 = cv2.resize(img, (int(w*s), int(h*s)), interpolation=cv2.INTER_AREA)
elif w < 1600:
    s = min(2200.0/w, 2.0); img2 = cv2.resize(img, (int(w*s), int(h*s)), interpolation=cv2.INTER_CUBIC)
else:
    s = 1.0; img2 = img
print("base size", img2.shape, "scale", s)

engine = RapidOCR()
res = engine(img2)
boxes = res.boxes
txts = res.txts
print("n boxes", len(boxes))
with open(r"research/user_12q_raw_boxes.json", "w", encoding="utf-8") as f:
    json.dump([{"text": t, "box": b.tolist() if hasattr(b,"tolist") else b} for t,b in zip(txts, boxes)], f, ensure_ascii=False, indent=1)

# underline detection prototype
gray = cv2.cvtColor(img2, cv2.COLOR_BGR2GRAY)
thr = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 31, 15)
kern = cv2.getStructuringElement(cv2.MORPH_RECT, (45, 1))
morph = cv2.morphologyEx(thr, cv2.MORPH_OPEN, kern)
contours, _ = cv2.findContours(morph, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
underlines = []
for c in contours:
    x, y, ww, hh = cv2.boundingRect(c)
    if ww >= 40 and 1 <= hh <= 14 and ww/hh >= 5:
        underlines.append({"x1": int(x/s), "y1": int(y/s), "x2": int((x+ww)/s), "y2": int((y+hh)/s), "w": int(ww/s), "h": int(hh/s)})
print("underlines", len(underlines))
for u in underlines[:30]:
    print(u)
json.dump(underlines, open(r"research/user_12q_ul.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

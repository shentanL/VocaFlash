# -*- coding: utf-8 -*-
import sys, time
sys.path.insert(0, "backend")
from app.core.ocr import OCRService as OS
from rapidocr import RapidOCR, OCRVersion, ModelType, LangRec

img = OS._load_image(r"research/user_12q.jpg")
base, sx, sy = OS._normalize_img(img)
print("base", base.shape)

t0 = time.time()
eng = RapidOCR(params={
    "Rec.ocr_version": OCRVersion.PPOCRV5,
    "Rec.model_type": ModelType.SERVER,
    "Rec.lang_type": LangRec.CH,
    "Global.text_score": 0.4,
})
print("engine init", round(time.time()-t0, 1), "s")
t1 = time.time()
res = eng(base)
r = OS._to_result(res, sx, sy)
print("ocr time", round(time.time()-t1, 1), "s conf", r["confidence"], "nlines", len(r["lines"]))
for i, l in enumerate(r["lines"]):
    if l["y"] and 50 <= l["y"] <= 860:
        print(i, "y=%.1f" % l["y"], "x=%.1f" % l["x"], repr(l["text"]))

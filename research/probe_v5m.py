# -*- coding: utf-8 -*-
import sys, time
sys.path.insert(0, "backend")
from app.core.ocr import OCRService as OS
from rapidocr import RapidOCR, OCRVersion, ModelType, LangRec

img = OS._load_image(r"research/user_12q.jpg")
base, sx, sy = OS._normalize_img(img)
t0 = time.time()
eng = RapidOCR(params={
    "Rec.ocr_version": OCRVersion.PPOCRV5,
    "Rec.model_type": ModelType.MOBILE,
    "Rec.lang_type": LangRec.CH,
    "Global.text_score": 0.4,
})
print("init", round(time.time()-t0,1))
t1 = time.time()
res = eng(base)
r = OS._to_result(res, sx, sy)
print("ocr", round(time.time()-t1,1), "conf", r["confidence"], "n", len(r["lines"]))
for i, l in enumerate(r["lines"]):
    if l["y"] and l["y"] < 200 or (l["y"] and l["y"] > 380 and l["y"] < 430):
        print(i, "y=%.1f" % l["y"], repr(l["text"]))

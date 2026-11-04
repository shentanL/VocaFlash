# -*- coding: utf-8 -*-
import sys, time
sys.path.insert(0, "backend")
from app.core.ocr import OCRService as OS
from rapidocr import RapidOCR, OCRVersion, ModelType, LangRec
import cv2

img = OS._load_image(r"research/user_12q.jpg")
base, sx, sy = OS._normalize_img(img)

eng = RapidOCR(params={
    "Rec.ocr_version": OCRVersion.PPOCRV5,
    "Rec.model_type": ModelType.SERVER,
    "Rec.lang_type": LangRec.CH,
    "Global.text_score": 0.3,
})

# small crops around each question number/bracket (left of first stem line)
# from earlier: Q1 mark y~54-90 x~89-139; Q2 y~114-147 x~72-252; Q3 y~165-212 x~70-399; Q4 y~258-305 x~84-315; Q5 y~321-352 x~214-678; Q6 y~387-424; Q7 y~437-485; Q8 y~538-571; Q9 y~604-641; Q10 y~663-704; Q11 y~727-760; Q12 y~785-825
boxes = [
    ("Q1", 60, 40, 260, 110), ("Q2", 60, 100, 280, 160), ("Q3", 60, 155, 420, 225),
    ("Q4", 60, 250, 330, 315), ("Q5", 200, 315, 700, 360), ("Q6", 60, 380, 400, 430),
    ("Q7", 60, 430, 620, 490), ("Q8", 60, 530, 390, 575), ("Q9", 60, 595, 470, 645),
    ("Q10", 60, 655, 650, 710), ("Q11", 60, 720, 680, 765), ("Q12", 60, 780, 690, 830),
]
for name, x1, y1, x2, y2 in boxes:
    x1b, y1b = int(x1*sx), int(y1*sy)
    x2b, y2b = int(x2*sx), int(y2*sy)
    crop = base[y1b:y2b, x1b:x2b]
    t0 = time.time()
    res = eng(crop)
    dt = round(time.time()-t0, 2)
    r = OS._to_result(res)
    txt = " | ".join(l["text"] for l in r["lines"])
    print(name, dt, "s ->", repr(txt[:120]))

# -*- coding: utf-8 -*-
import time, sys, json
sys.path.insert(0, "backend")
from app.core.ocr import OCRService

svc = OCRService()
t0 = time.time()
r = svc.recognize(r"research/user_12q.jpg")
print("time", round(time.time()-t0, 2), "conf", r.get("confidence"), "lines", len(r.get("lines", [])))
for ln in r.get("lines", [])[:8]:
    print(ln)
json.dump(r, open(r"research/user_12q_boxes.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

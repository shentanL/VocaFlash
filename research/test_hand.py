# -*- coding: utf-8 -*-
import json, time, urllib.request

img_path = "uploads/wrongs/5d1e8d519c15_q1_01594a27.jpg".rsplit("/", 1)[0] + "/../" + json.load(open(r"research/live_ocr.json", encoding="utf-8"))["image_path"].split("/")[-1]
# simpler: use image_path from live_ocr
d = json.load(open(r"research/live_ocr.json", encoding="utf-8"))
body = json.dumps({"image_path": d["image_path"]}).encode("utf-8")
req = urllib.request.Request("http://127.0.0.1:8300/api/wrongs/handboost", data=body,
                             headers={"Content-Type": "application/json"})
t0 = time.time()
try:
    with urllib.request.urlopen(req, timeout=200) as resp:
        r = json.loads(resp.read().decode("utf-8"))
    print("handboost elapsed", round(time.time()-t0,1), "count", r.get("count"))
    for q in r.get("questions", []):
        print("  no", q.get("no"), "marks", q.get("marked_answers"), "stem:", q.get("question", "")[:60])
except Exception as e:
    print("FAILED after", round(time.time()-t0,1), "s:", e)

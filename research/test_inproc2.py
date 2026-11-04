# -*- coding: utf-8 -*-
import sys, tempfile, json
sys.path.insert(0, "backend")
from fastapi.testclient import TestClient
from app.main import create_app
from app.core.ocr import OCRService
from app.core import question_parser
from pathlib import Path

tmp = tempfile.TemporaryDirectory()
app = create_app(str(tmp.name + "/t.db"))
client = TestClient(app)
client.__enter__()
try:
    with open(r"research/user_12q.jpg", "rb") as f:
        r = client.post("/api/wrongs/ocr", files={"file": ("user_12q.jpg", f.read(), "image/jpeg")})
    d = r.json()
    lines = d["ocr"]["lines"]
    print("first line keys:", list(lines[0].keys()))
    print("sample:", lines[0])
    print("n lines", len(lines))
    qs = question_parser.split_questions_geo(lines)
    print("qs", len(qs), "with bbox:", sum(1 for q in qs if q.get("bbox")))
    if qs:
        print("q1 bbox", qs[0].get("bbox"))
    # try crop directly
    full = Path(app.state.upload_dir) / d["image_path"].replace("uploads/", "")
    print("full exists", full.exists())
    items = [{"no": q.get("no") or i, "bbox": q["bbox"]} for i, q in enumerate(qs, 1) if q.get("bbox")]
    crops = OCRService.crop_questions(str(full), items, Path(app.state.upload_dir) / "wrongs", "dbg")
    print("direct crops", len(crops))
finally:
    client.__exit__(None, None, None)
    client.close()
    tmp.cleanup()

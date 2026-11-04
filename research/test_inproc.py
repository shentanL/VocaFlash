# -*- coding: utf-8 -*-
import sys, tempfile, traceback
sys.path.insert(0, "backend")
from fastapi.testclient import TestClient
from app.main import create_app

tmp = tempfile.TemporaryDirectory()
app = create_app(str(tmp.name + "/t.db"))
client = TestClient(app)
client.__enter__()
try:
    with open(r"research/user_12q.jpg", "rb") as f:
        r = client.post("/api/wrongs/ocr", files={"file": ("user_12q.jpg", f.read(), "image/jpeg")})
    print("status", r.status_code)
    d = r.json()
    print("crops", len(d.get("crops", [])))
    print("underlines", len(d.get("underlines", [])))
    for c in d.get("crops", [])[:3]:
        print("  ", c)
except Exception:
    traceback.print_exc()
finally:
    client.__exit__(None, None, None)
    client.close()
    tmp.cleanup()

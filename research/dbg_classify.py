# -*- coding: utf-8 -*-
import sys, tempfile, traceback, json
sys.path.insert(0, "backend")
from fastapi.testclient import TestClient
from app.main import create_app

tmp = tempfile.TemporaryDirectory()
app = create_app(str(tmp.name + "/t.db"))
client = TestClient(app)
client.__enter__()
try:
    r = client.post("/api/wrongs/classify", json={
        "items": [
            {"no": 1, "question": "Q one here for test.", "options": {"A": "a", "B": "b"}},
            {"no": None, "question": "Another question here.", "options": {}},
        ]})
    print("status", r.status_code)
    print(r.text[:500])
except Exception:
    traceback.print_exc()
finally:
    client.__exit__(None, None, None)
    client.close()
    tmp.cleanup()

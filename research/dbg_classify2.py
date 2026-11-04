# -*- coding: utf-8 -*-
import sys, tempfile, json, time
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
            {"no": 1, "question": "The reason why he was late was that he missed the bus.", "options": {"A": "because", "B": "that", "C": "why", "D": "for"}},
            {"no": 2, "question": "Up to now I haven't known ____ that company will buy the machine ____ or not.", "options": {}},
        ]})
    print("status", r.status_code)
    d = r.json()
    print("source", d.get("source"), "n", len(d.get("items", [])))
    for it in d.get("items", []):
        print("  ", it)
except Exception as e:
    import traceback; traceback.print_exc()
finally:
    client.__exit__(None, None, None)
    client.close()
    tmp.cleanup()

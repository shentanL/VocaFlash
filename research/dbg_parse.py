# -*- coding: utf-8 -*-
import json, urllib.request, uuid, sys
sys.path.insert(0, "backend")

def post(path, data=None, headers=None):
    req = urllib.request.Request("http://127.0.0.1:8300" + path, data=data, headers=headers or {})
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read().decode("utf-8"))

boundary = uuid.uuid4().hex
raw = open(r"research/user_12q.jpg", "rb").read()
body = (("--" + boundary + "\r\n").encode()
    + b'Content-Disposition: form-data; name="file"; filename="q.jpg"\r\n'
    + b"Content-Type: image/jpeg\r\n\r\n" + raw + b"\r\n"
    + ("--" + boundary + "--\r\n").encode())
r = post("/api/wrongs/ocr", data=body, headers={"Content-Type": "multipart/form-data; boundary=" + boundary})
lines = r["ocr"]["lines"]
print("first 3 lines:", [l["text"] for l in lines[:3]])
from app.core import question_parser
qs = question_parser.split_questions_geo(lines)
print("qs", len(qs))
for q in qs[:4]:
    print("  no", q.get("no"), q["question"][:60])
# also try plain text parse
text = "\n".join(l["text"] for l in lines)
qs2 = question_parser.split_questions(text)
print("plain qs", len(qs2))
for q in qs2[:4]:
    print("  no", q.get("no"), q["question"][:60])

# -*- coding: utf-8 -*-
import json, urllib.request, uuid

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
uls = r["underlines"]
print("uls", len(uls), [u for u in uls if u["y1"] < 220])
for l in r["ocr"]["lines"][:6]:
    print(l)

# -*- coding: utf-8 -*-
import io, json, time, urllib.request, uuid, sys

boundary = uuid.uuid4().hex
data = open(r"research/user_12q.jpg", "rb").read()
body = (
    ("--" + boundary + "\r\n").encode()
    + b'Content-Disposition: form-data; name="file"; filename="user_12q.jpg"\r\n'
    + b"Content-Type: image/jpeg\r\n\r\n"
    + data + b"\r\n"
    + ("--" + boundary + "--\r\n").encode()
)
req = urllib.request.Request("http://127.0.0.1:8300/api/wrongs/ocr", data=body, headers={"Content-Type": "multipart/form-data; boundary=" + boundary})
t0 = time.time()
with urllib.request.urlopen(req, timeout=120) as resp:
    r = json.loads(resp.read().decode("utf-8"))
print("elapsed", round(time.time()-t0, 1), "s")
print("image_path", r.get("image_path"))
print("underlines", len(r.get("underlines", [])))
crops = r.get("crops", [])
print("crops", len(crops))
for c in crops:
    print("  q", c["no"], "ul", len(c.get("underlines", [])), c["image_path"])
print("ocr lines", len(r["ocr"]["lines"]), "conf", r["ocr"]["confidence"])
print("ocr text head:", r["ocr"]["text"][:200])

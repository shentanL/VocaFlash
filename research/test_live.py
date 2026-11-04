# -*- coding: utf-8 -*-
import json, time, urllib.request, uuid

def post_img(path):
    boundary = uuid.uuid4().hex
    data = open(path, "rb").read()
    body = (("--" + boundary + "\r\n").encode()
        + b'Content-Disposition: form-data; name="file"; filename="q.jpg"\r\n'
        + b"Content-Type: image/jpeg\r\n\r\n" + data + b"\r\n"
        + ("--" + boundary + "--\r\n").encode())
    req = urllib.request.Request("http://127.0.0.1:8300/api/wrongs/ocr", data=body,
                                 headers={"Content-Type": "multipart/form-data; boundary=" + boundary})
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read().decode("utf-8"))

t0 = time.time()
r = post_img(r"research/user_12q.jpg")
print("ocr elapsed", round(time.time()-t0,1))
print("crops", len(r.get("crops", [])), "underlines", len(r.get("underlines", [])))
print("first crop:", r.get("crops", [{}])[0])
open(r"research/live_ocr.json", "w", encoding="utf-8").write(json.dumps(r, ensure_ascii=False))
print("saved live_ocr.json")

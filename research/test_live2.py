# -*- coding: utf-8 -*-
import json, time, urllib.request, uuid

def post(path, data=None, headers=None):
    req = urllib.request.Request("http://127.0.0.1:8300" + path, data=data, headers=headers or {})
    with urllib.request.urlopen(req, timeout=200) as resp:
        return json.loads(resp.read().decode("utf-8"))

# 1) OCR with real page
boundary = uuid.uuid4().hex
raw = open(r"research/user_12q.jpg", "rb").read()
body = (("--" + boundary + "\r\n").encode()
    + b'Content-Disposition: form-data; name="file"; filename="q.jpg"\r\n'
    + b"Content-Type: image/jpeg\r\n\r\n" + raw + b"\r\n"
    + ("--" + boundary + "--\r\n").encode())
t0 = time.time()
r = post("/api/wrongs/ocr", data=body, headers={"Content-Type": "multipart/form-data; boundary=" + boundary})
print("ocr", round(time.time()-t0,1), "s | underlines", len(r["underlines"]), "| crops", r["crops"])
print("---- ocr text with blanks ----")
print(r["ocr"]["text"][:900])
# 2) parse -> classify
parse = post("/api/wrongs/parse", data=json.dumps({"text": r["ocr"]["text"], "lines": r["ocr"]["lines"]}).encode(), headers={"Content-Type": "application/json"})
print("parsed", parse["count"])
t1 = time.time()
cl = post("/api/wrongs/classify", data=json.dumps({"items": [{"no": q.get("no"), "question": q["question"], "options": q["options"]} for q in parse["questions"]]}).encode(), headers={"Content-Type": "application/json"})
print("classify", round(time.time()-t1,1), "s source", cl["source"], "n", len(cl["items"]))
for it in cl["items"]:
    print("  no", it.get("no"), "|", it.get("category"), "| ans", it.get("answer"), "|", it.get("reason"))

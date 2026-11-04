# -*- coding: utf-8 -*-
import urllib.request, json, sys
sys.stdout.reconfigure(encoding="utf-8")
try:
    d = json.load(urllib.request.urlopen("http://127.0.0.1:8300/api/ai/status"))
    print("status:", d)
except Exception as e:
    print("err:", e)
# 试一次 explain_wrong
try:
    body = json.dumps({"question":"The doctor told me ___ to take the medicine.","options":{"A":"I","B":"me","C":"my","D":"mine"},"your_answer":"I","correct_answer":"me"}).encode()
    req = urllib.request.Request("http://127.0.0.1:8300/api/ai/explain/wrong", data=body, headers={"Content-Type":"application/json"})
    d = json.load(urllib.request.urlopen(req, timeout=30))
    print("explain_wrong:", json.dumps(d, ensure_ascii=False)[:300])
except Exception as e:
    print("explain_wrong err:", e)

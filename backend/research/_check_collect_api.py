# -*- coding: utf-8 -*-
import urllib.request, json, sys
sys.stdout.reconfigure(encoding="utf-8")

def post(url, body):
    req = urllib.request.Request("http://127.0.0.1:8300" + url, data=json.dumps(body).encode(), headers={"Content-Type":"application/json"})
    return json.load(urllib.request.urlopen(req))

# 标准学习：答模糊
d = post("/api/sessions/start", {"deck_key":"zhuanshengben","session_type":"normal"})
c = d["cards"][0]
r = post(f"/api/sessions/{d['session_id']}/answer", {"word_id": c["word_id"], "quality": 3})
print("模糊 -> collected:", r.get("collected"), "| word:", c["word"])

# 拼写：故意打错
d2 = post("/api/sessions/start", {"deck_key":"zhuanshengben","session_type":"spelling"})
c2 = d2["cards"][0]
r2 = post(f"/api/sessions/{d2['session_id']}/answer", {"word_id": c2["word_id"], "quality": 3, "spelling": "zzz"})
print("拼写错 -> collected:", r2.get("collected"), "| word:", c2.get("word_secret"))

# 认识不收录
d3 = post("/api/sessions/start", {"deck_key":"zhuanshengben","session_type":"normal"})
c3 = d3["cards"][0]
r3 = post(f"/api/sessions/{d3['session_id']}/answer", {"word_id": c3["word_id"], "quality": 5})
print("认识 -> collected:", r3.get("collected"))

# 生词本列表确认
g = json.load(urllib.request.urlopen("http://127.0.0.1:8300/api/words/collected?limit=50"))
print("生词本总量:", g["total"])

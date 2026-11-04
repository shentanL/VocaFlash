# -*- coding: utf-8 -*-
"""把 homework_bank.json 导入自建题库（通过 API，去重）。"""
import sys, json, urllib.request, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
API = "http://127.0.0.1:8300"

d = json.load(open("homework_bank.json", encoding="utf-8"))
qs = d["questions"]
print("raw:", len(qs))

# 已有的自建题（去重用）
def get_existing():
    existing = set()
    off = 0
    while True:
        req = urllib.request.Request(API + "/api/practice/custom?limit=100&offset=%d" % off)
        r = json.load(urllib.request.urlopen(req))
        items = r.get("items", []) or r.get("questions", [])
        if not items:
            break
        for it in items:
            existing.add((it.get("question") or "").strip())
        off += len(items)
        if off >= (r.get("total") or 0):
            break
    return existing

existing = get_existing()
print("existing custom:", len(existing))

def to_item(q):
    return {
        "question": q.get("question", ""),
        "options": q.get("options") or {},
        "correct_answer": q.get("answer", "") or "",
        "explanation": q.get("explanation", "") or "",
        "category": q.get("category", ""),
        "source": q.get("source", ""),
        "context": q.get("context", ""),
        "qtype": q.get("qtype", ""),
        "difficulty": 2,
    }

items = []
seen = set()
for q in qs:
    key = (q.get("source") or "") + "|" + (q.get("question") or "").strip()
    if not (q.get("question") or "").strip() or key in seen:
        continue
    seen.add(key)
    items.append(to_item(q))

print("to import:", len(items))
# 分批提交（每批 200）
added = 0
for i in range(0, len(items), 200):
    batch = items[i:i+200]
    body = json.dumps({"items": batch}).encode()
    req = urllib.request.Request(API + "/api/practice/custom/items", data=body, headers={"Content-Type": "application/json"})
    try:
        r = json.load(urllib.request.urlopen(req))
        added += r.get("count", 0)
        print("batch", i//200+1, "added", r.get("count", 0))
    except Exception as e:
        print("batch FAIL", e)
print("TOTAL added:", added)

# -*- coding: utf-8 -*-
"""验证：OCR 整面解析提取共享材料 + 批量入库带 context"""
import sys, io, json, urllib.request
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
def post(url, payload):
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={'Content-Type':'application/json'})
    return json.load(urllib.request.urlopen(req, timeout=15))

# 模拟一页阅读题：材料 + 2 道小题
text = """Passage: The sun is a star at the center of our solar system. It is a nearly perfect sphere of hot plasma, heated to incandescence by nuclear fusion reactions in its core. The sun radiates energy mainly as light, ultraviolet, and infrared radiation, and is the most important source of energy for life on Earth.

1. What is the sun?
A. A planet B. A star C. A moon D. A comet

2. How does the sun radiate energy?
A. As sound B. As light C. As wind D. As water"""
r = post('http://127.0.0.1:8300/api/wrongs/parse', {'text': text})
print("识别题数:", r.get('count'))
for q in r.get('questions', []):
    print("  题", q.get('no'), "| 题干:", (q.get('question') or '')[:40])
    print("    context:", (q.get('context') or '')[:60])
# 批量入库
items = [{'question': q['question'], 'options': q.get('options'), 'context': q.get('context','')} for q in r.get('questions',[])]
saved = post('http://127.0.0.1:8300/api/wrongs/batch', {'items': items, 'image_path': ''})
print("批量入库:", len(saved.get('items',[])), "道")
for it in saved.get('items',[]):
    print("  入库题:", (it['question'])[:30], "| context:", (it.get('context') or '')[:50])

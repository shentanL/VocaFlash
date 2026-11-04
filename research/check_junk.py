# -*- coding: utf-8 -*-
import json, io, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
raw = open(r"backend/app/data/exam_bank.json", encoding="utf-8").read()
print("first 300:", repr(raw[:300]))
print("starts with [", raw.lstrip()[:1])
# count writing sections and garbage occurrences
d = json.loads(raw)
markers = ["注：篇幅有限", "下载真题及答案解析", "猜你喜欢", "关于我们", "机构推荐", "粉笔教育", "华图教育", "中公教育"]
cnt = 0
for paper in d:
    for sec in paper.get("sections", []):
        for q in sec.get("questions", []):
            for f in ("question", "answer", "outline", "chinese"):
                v = q.get(f) or ""
                if any(m in v for m in markers):
                    cnt += 1
print("fields containing junk markers:", cnt)

# -*- coding: utf-8 -*-
"""把格木语法讲义 md 切成章节结构(正文区: 152 行起, 标题带 #)。

输出: research/gemu_sections.json {"sections": [{level, title, text}]}
"""
import json
import re
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
md = (BASE / "research/gemu_grammar.md").read_text(encoding="utf-8")
lines = md.splitlines()

# 正文区起点: 第一个 "# 第X部分"(目录区 152 行前全部跳过)
start = 0
for i, ln in enumerate(lines):
    if re.match(r"^#+\s+第[一二三四五六七八九十]+部分", ln.strip()):
        start = i
        break
print(f"正文区起点: 行 {start + 1}")

H_T = re.compile(r"^(#{1,4})\s*(第[一二三四五六七八九十]+部分|第[一二三四五六七八九十]+章|第[一二三四五六七八九十]+节)?\s*(.*)$")
H_SUB = re.compile(r"^([一二三四五六七八九十]+)、(.*)$")

def clean(s):
    s = s.replace("> ", "").replace("\u3000", " ")
    return re.sub(r"\s+", " ", s).strip()

sections = []
cur = {"level": 0, "title": "", "text": ""}
buf = []

def flush():
    global cur
    if cur["title"] and buf:
        cur["text"] = " ".join(x for x in buf if x)
        if len(cur["text"]) > 50:
            sections.append(cur)
    cur = {"level": 0, "title": "", "text": ""}
    buf.clear()

for ln in lines[start:]:
    s = clean(ln)
    if not s:
        continue
    if re.fullmatch(r"\d{1,3}", s):
        continue
    m = H_T.match(ln.strip())
    if m and (m.group(2) or (m.group(3) and not re.search(r"[.!?]$", m.group(3)))):
        if m.group(2):
            flush()
            cur = {"level": len(m.group(1) or ""), "title": m.group(2) + ((" " + m.group(3)) if m.group(3) else ""), "text": ""}
            buf.clear()
            continue
        # 只有正文无序号(如 "# 语音总论")也开新段
        flush()
        cur = {"level": len(m.group(1) or ""), "title": m.group(3), "text": ""}
        buf.clear()
        continue
    sm = H_SUB.match(s)
    if sm and len(s) < 80:
        flush()
        cur = {"level": 5, "title": sm.group(1) + "、" + sm.group(2), "text": ""}
        buf.clear()
        continue
    buf.append(s)
flush()

print(f"正文段数: {len(sections)}")
import collections
lens = collections.Counter(s["level"] for s in sections)
print("层级:", dict(lens))
sizes = [len(s["text"]) for s in sections]
print(f"字数: 总 {sum(sizes)} | 段均 {sum(sizes)//max(1,len(sizes))} | 最长 {max(sizes)}")

out = BASE / "research/gemu_sections.json"
out.write_text(json.dumps({"sections": sections}, ensure_ascii=False), encoding="utf-8")
print("已存 gemu_sections.json")
for s in sections:
    if s["level"] <= 3:
        print(f"  [{s['level']}] {s['title']} ({len(s['text'])}字)")

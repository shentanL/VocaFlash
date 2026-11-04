import re, html
s = open("research/coga_usable.html", encoding="utf-8").read()
# 提取 design pattern 标题（COGA 每个 pattern 是一个 section）
titles = re.findall(r'<h[34][^>]*>(.*?)</h[34]>', s, re.S)
seen = []
for t in titles:
    t = html.unescape(re.sub(r"<[^>]+>", "", t)).strip()
    t = re.sub(r"\s+", " ", t)
    if t and t not in seen and len(t) < 80:
        seen.append(t)
for t in seen: print(t)

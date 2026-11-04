import re, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
html = open(r'research/aipta_zj.html', encoding='utf-8', errors='ignore').read()
print('len:', len(html))
links = re.findall(r'href="([^"]+)"[^>]*>([^<]{4,80})</a>', html)
seen = set()
for u,t in links:
    key = (u, t.strip())
    if key in seen: continue
    seen.add(key)
    if 'zj' in u or '浙江' in t or '专升本' in t:
        print(t.strip()[:60], '=>', u)

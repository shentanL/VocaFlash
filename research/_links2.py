import re, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
t = open(r'research/aipta_pack_m.html', encoding='utf-8', errors='ignore').read()
for m in re.finditer(r'(?:href|src|data-url)="([^"]+)"', t):
    u = m.group(1)
    print(u)

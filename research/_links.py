import re, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
t = open(r'research/aipta_pack.html', encoding='utf-8', errors='ignore').read()
for m in re.finditer(r'(?:href|src)="([^"]+)"', t):
    u = m.group(1)
    if any(x in u.lower() for x in ['.zip','.rar','.pdf','.doc','.7z','upload','download','file','pan']):
        print(u)

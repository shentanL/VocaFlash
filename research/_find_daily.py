import os, re, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
root = r'backend/app'
for dirpath, _, files in os.walk(root):
    for f in files:
        if f.endswith('.py'):
            p = os.path.join(dirpath, f)
            t = open(p, encoding='utf-8').read()
            if 'upsert_daily_stats' in t:
                for m in re.finditer(r'upsert_daily_stats', t):
                    print(p, '->', t[max(0,m.start()-60):m.start()+40].replace(chr(10),' '))

import os, re, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
root = r'backend/app'
for dirpath, _, files in os.walk(root):
    for f in files:
        if f.endswith('.py'):
            p = os.path.join(dirpath, f)
            t = open(p, encoding='utf-8').read()
            for pat in ['CREATE TABLE', 'INSERT INTO', 'record_', 'def count', 'learned', 'phoneme']:
                if pat in t:
                    for m in re.finditer(pat, t):
                        pass
            if 'pronounce' in p or 'phonetics' in p:
                print('===', p)
                for m in re.finditer(r'def \w+', t):
                    print('  ', m.group(0))

import re, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
for f in ['study.js','tutorials.js','practice.js','vocab.js','pronounce.js']:
    t = open(r'backend/frontend/assets/'+f, encoding='utf-8').read()
    finds = re.findall(r'qs\.get\("([^"]+)"\)', t)
    print(f, '->', sorted(set(finds)))
    # 是否自动开始
    if f == 'study.js':
        print('   auto-start?', 'auto' in t, '| mode触发start?', re.findall(r'if\s*\(.*mode.*\)\s*\{', t)[:2])

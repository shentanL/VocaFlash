import re, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
t = open(r'backend/frontend/assets/tutorials.js', encoding='utf-8').read()
i = t.find('get("open")')
print('context:', t[max(0,i-200):i+200])
# 找 open 变量使用
for m in re.finditer(r'open', t):
    pass
print('--- open 出现 ---')
for m in re.finditer(r'\bopen\b', t):
    print(m.start(), t[max(0,m.start()-60):m.start()+60].replace(chr(10),' '))

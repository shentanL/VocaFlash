import sys, io, re
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
t = open(r'backend/frontend/assets/pronounce.js', encoding='utf-8').read()
print('API calls:', sorted(set(re.findall(r'api(?:Post|Get)\(["\']([^"\']+)', t))))
# 找录音/评分触发点
for m in re.finditer(r'(record|score|attempt|upload|blob|audio)', t, re.I):
    pass
print('=== 录音/评分相关 ===')
for m in re.finditer(r'(async function|function) (\w+)', t):
    print(m.group(2))

import re, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
t = open(r'research/aipta_2018.txt', encoding='utf-8').read()
head_idx = t.find('选择题部分')
if head_idx >= 0: t = t[head_idx:]
f2 = t.find('Format Ⅱ')
seg_read = t[:f2]
q_pat = re.compile(r'\n(\d{1,2})、')
positions = [(int(m.group(1)), m.start()) for m in q_pat.finditer(seg_read)]
print('题号位置:', positions[:25])
# 找题1 前后内容
p1 = next((p for n,p in positions if n==1), None)
if p1:
    print('--- 题1 前 300 ---')
    print(repr(seg_read[max(0,p1-300):p1]))

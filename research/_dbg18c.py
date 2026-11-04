import re, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
t = open(r'research/aipta_2018.txt', encoding='utf-8').read()
head_idx = t.find('选择题部分')
if head_idx >= 0: t = t[head_idx:]
f2 = t.find('Format Ⅱ')
seg_read = t[:f2]
q_pat = re.compile(r'\n(\d{1,2})、')
positions = [(int(m.group(1)), m.start()) for m in q_pat.finditer(seg_read)]
def find_pos(n):
    for no,pos in positions:
        if no==n: return pos
    return None
s = find_pos(1); e = find_pos(6)
qseg = seg_read[s:e]
# 取题5 body
ms = list(re.finditer(r'(\d{1,2})、(.*?)(?=\n\d{1,2}、|\Z)', qseg, re.S))
no5, body5 = int(ms[-1].group(1)), ms[-1].group(2)
print('题5 body 末尾 500:')
print(repr(body5[-500:]))

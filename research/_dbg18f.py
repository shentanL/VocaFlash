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
# 题5 body = seg[pos(5):pos(6)]
s5, e6 = find_pos(5), find_pos(6)
body5 = seg_read[s5:e6]
print('=== 题5 body 完整 ===')
print(body5)

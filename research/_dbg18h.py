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
s6, e11 = find_pos(6), find_pos(11)
seg = seg_read[s6:e11]
print('题6-11 区域，len:', len(seg))
# 打印题9、10 附近
i9 = seg.find('9、')
i10 = seg.find('10、')
print('--- 题9 ---')
print(seg[i9:i9+400])
print('--- 题10 ---')
print(seg[i10:i10+300])

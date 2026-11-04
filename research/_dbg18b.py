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
print('=== qseg 题1-5 ===')
print(qseg[:200])
print('...')
print(qseg[-400:])
# 测试正则
for m in re.finditer(r'(\d{1,2})、(.*?)(?=\n\d{1,2}、|\Z)', qseg, re.S):
    no, body = int(m.group(1)), m.group(2)
    opts_m = list(re.finditer(r'([A-D])[．.](.*?)(?=[A-D][．.]|\Z)', body, re.S))
    print(f'题{no}: opts {len(opts_m)}, body len {len(body)}')
    if no==5 and opts_m:
        tail = body[opts_m[-1].end():].strip()
        print('  题5 tail:', tail[:150])

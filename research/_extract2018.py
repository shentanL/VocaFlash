import re, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
t = open(r'research/2018_jinchutou.txt', encoding='utf-8').read()
pat = re.compile(r'([A-D])(?:\.|\uff09)?\u221a')
for m in pat.finditer(t):
    ctx = re.sub(r'\s+', ' ', t[max(0,m.start()-70):m.start()+1])
    print(m.group(1), '|', ctx[-70:])

import sys, io, re
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
for f in ['2025_exam','2024_exam']:
    t = open(r'research/'+f+'.txt', encoding='utf-8').read()
    print('=====', f, 'chars:', len(t))
    for kw in ['Passage One','Passage Two','Passage Three','Passage Four','七选五','Format','选词','Banked','完形','Cloze','Short Answer','篇章','Translation','Writing','汉译英','英译汉','作文']:
        c = len(re.findall(re.escape(kw), t, flags=re.I))
        if c: print(f'  {kw}: {c}')

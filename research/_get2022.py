import re, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
t = open(r'research/aipta_2022.txt', encoding='utf-8').read()
i = t.find('Part Ⅱ Integrated Testing') if 'Part Ⅱ Integrated Testing' in t else t.find('Part II Integrated Testing')
seg = t[i:]
for no in ('48', '50'):
    m = re.search(no + r'、\s*(.*?)(?=\n\d{1,2}、|\Z)', seg, re.S)
    if m:
        print(no, '->', re.sub(r'\s+',' ', m.group(1))[:200])

import re, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
kws = {
 'Passage One': r'Passage\s*One',
 'Passage Four': r'Passage\s*Four',
 '七选五': r'七选五',
 '选词填空': r'选词填空|Banked',
 '完形': r'完形填空|Cloze',
 '篇章问答': r'篇章问答|Short Answer|Section B',
 '翻译': r'Translation',
 '写作': r'Writing',
}
for year in ['2017','2018','2019','2020','2021','2022','2023']:
    t = open(r'research/aipta_'+year+'.txt', encoding='utf-8').read()
    print('===', year, '===')
    for name, pat in kws.items():
        c = len(re.findall(pat, t, flags=re.I))
        print(f'  {name}: {c}')

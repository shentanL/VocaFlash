import re, sys, io, html as h
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
for year in ['2017','2018','2019','2020','2021','2022','2023']:
    html = open(r'research/aipta_'+year+'.html', encoding='utf-8', errors='ignore').read()
    text = re.sub(r'<script.*?</script>', '', html, flags=re.S)
    text = re.sub(r'<style.*?</style>', '', text, flags=re.S)
    text = re.sub(r'<br\s*/?>', '\n', text, flags=re.I)
    text = re.sub(r'</p>', '\n', text, flags=re.I)
    text = re.sub(r'<[^>]+>', '', text)
    text = h.unescape(text)
    text = re.sub(r'[ \t\u00a0]+', ' ', text)
    text = re.sub(r'\n\s*\n+', '\n', text)
    open(r'research/aipta_'+year+'.txt','w',encoding='utf-8').write(text)
    # summary of section markers
    for kw in ['Passage One','Passage Two','Passage Three','Passage Four','七选五','选词填空','完形填空','篇章问答','Translation','Writing','Section A','Section B','Format I','Format II']:
        c = len(re.findall(re.escape(kw), text))
        if c: print(year, kw, c)
    print('---')

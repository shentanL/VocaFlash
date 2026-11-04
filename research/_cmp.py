import json, sys, io, re
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
bank = json.load(open('backend/app/data/exam_bank.json', encoding='utf-8'))
for e in bank:
    if e.get('source')=='2023_浙江_新迈':
        p1 = e['sections'][0]['passage']
        break
t = open(r'research/aipta_2023.txt', encoding='utf-8').read()
aipta_p1 = t[t.find('Distinctive handmade'):t.find('1、')]
def norm(s):
    s = re.sub(r'\s+','', s)
    for a,b in [('\u2019',"'"),('\u2018',"'"),('\u201c',''),('\u201d',''),('\uff0c',','),('\u3002','.'),('\uff01','!'),('\uff1f','?')]:
        s = s.replace(a,b)
    return s
np_, na = norm(p1), norm(aipta_p1)
print('bank p1 len:', len(np_), '| aipta p1 len:', len(na))
print('head match:', np_[:60]==na[:60])
print('bank head:', np_[:100])
print('aipta head:', na[:100])

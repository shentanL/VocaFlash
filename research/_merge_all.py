import json, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
full = json.load(open('backend/app/data/exam_full_zj.json', encoding='utf-8'))
e2024 = json.load(open('backend/app/data/exam_2024_zj_full.json', encoding='utf-8'))
e2025 = json.load(open('backend/app/data/exam_2025_zj_full.json', encoding='utf-8'))
# 排除已存在年份
years = {e['year'] for e in full}
for e in e2024 + e2025:
    if e['year'] not in years:
        full.append(e)
full.sort(key=lambda e: e['year'])
# 校验每个卷
for e in full:
    total = sum(len(s.get('questions',[])) for s in e['sections'])
    nos = []
    ok = True
    for s in e['sections']:
        for q in s.get('questions',[]):
            nos.append(q['no'])
    missing = [n for n in range(1,72) if n not in nos]
    dup = len(nos) != len(set(nos))
    print(e['year'], e['source'], '| 总题数:', total, '| 缺题号:', missing, '| 重复:', dup)
json.dump(full, open('backend/app/data/exam_full_zj.json','w',encoding='utf-8'), ensure_ascii=False, indent=1)
print('total papers:', len(full))

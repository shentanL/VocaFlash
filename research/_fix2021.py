import json, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
p = 'backend/app/data/exam_full_zj.json'
full = json.load(open(p, encoding='utf-8'))
for e in full:
    if e['year']==2021:
        for s in e['sections']:
            if '完形' in s.get('title',''):
                qs = s['questions']
                # 按 no 排序插入 49
                q49 = {"no": 49, "question": "第 49 空",
                       "options": {"A":"made","B":"raised","C":"caused","D":"carried"},
                       "answer": "C"}
                qs.append(q49)
                qs.sort(key=lambda x: x['no'])
                s['questions'] = qs
                print('2021 完形题数 now:', len(qs), 'nos:', [q['no'] for q in qs])
        break
json.dump(full, open(p,'w',encoding='utf-8'), ensure_ascii=False, indent=1)
print('saved')

import json, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
p = 'backend/app/data/exam_full_zj.json'
full = json.load(open(p, encoding='utf-8'))
FIX = {
 48: {"A":"at","B":"from","C":"on","D":"over"},
 50: {"A":"for","B":"on","C":"up","D":"with"},
}
for e in full:
    if e['year']==2022:
        for s in e['sections']:
            if '完形' in s.get('title',''):
                for q in s['questions']:
                    if q['no'] in FIX:
                        q['options'] = FIX[q['no']]
                        print('fixed', q['no'], q['options'])
json.dump(full, open(p,'w',encoding='utf-8'), ensure_ascii=False, indent=1)

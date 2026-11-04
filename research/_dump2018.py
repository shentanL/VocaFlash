import sys, io, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
full = json.load(open('backend/app/data/exam_full_zj.json', encoding='utf-8'))
for e in full:
    if e['year']==2018:
        for i,s in enumerate(e['sections'][:4]):
            print('---', s['title'], '---')
            print('passage:', s['passage'][:200])
            for q in s['questions']:
                print(' ', q['no'], q['question'][:65], '|', list(q['options'].values()))
            print()
        break

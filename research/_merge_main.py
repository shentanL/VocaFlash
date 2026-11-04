import json, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
main = json.load(open('backend/app/data/exam_bank.json', encoding='utf-8'))
full = json.load(open('backend/app/data/exam_full_zj.json', encoding='utf-8'))
# 主库中已有 source 集合
existing = {e['source'] for e in main}
added = 0
for e in full:
    if e['source'] not in existing:
        main.append(e)
        added += 1
        existing.add(e['source'])
# 排序：浙江完整卷优先
def sort_key(e):
    zj = 0 if e.get('province')=='浙江' else 1
    full = 0 if '完整卷' in e.get('source','') else 1
    return (zj, full, -(e.get('year') or 0))
main.sort(key=sort_key)
json.dump(main, open('backend/app/data/exam_bank.json','w',encoding='utf-8'), ensure_ascii=False, indent=1)
print('added:', added, '| total exams:', len(main))
for e in main[:12]:
    print(' ', e.get('source'), e.get('year'), '| sections:', len(e['sections']))

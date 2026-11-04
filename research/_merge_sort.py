# -*- coding: utf-8 -*-
import json, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
main = json.load(open('backend/app/data/exam_bank.json', encoding='utf-8'))
def sort_key(e):
    zj = 0 if e.get('province') == '浙江' else 1
    # 完整卷（含"完整卷"字样）最优先
    is_full = 0 if '完整卷' in e.get('source', '') else 1
    year = -(e.get('year') or 0)
    return (zj, is_full, year)
main.sort(key=sort_key)
json.dump(main, open('backend/app/data/exam_bank.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for e in main[:12]:
    print(' ', e.get('source'), e.get('year'), '| sections:', len(e['sections']))

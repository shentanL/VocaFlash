# -*- coding: utf-8 -*-
import json, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
main = json.load(open('backend/app/data/exam_bank.json', encoding='utf-8'))
full = json.load(open('backend/app/data/exam_full_zj.json', encoding='utf-8'))
full_sources = {e['source'] for e in full}
# 移除主库中旧完整卷
main = [e for e in main if e['source'] not in full_sources]
# 加入新完整卷
main += full
def sort_key(e):
    zj = 0 if e.get('province')=='浙江' else 1
    is_full = 0 if '完整卷' in e.get('source','') else 1
    return (zj, is_full, -(e.get('year') or 0))
main.sort(key=sort_key)
json.dump(main, open('backend/app/data/exam_bank.json','w',encoding='utf-8'), ensure_ascii=False, indent=1)
print('total exams:', len(main))

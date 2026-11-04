# -*- coding: utf-8 -*-
import json, re, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
p = 'backend/app/data/exam_full_zj.json'
full = json.load(open(p, encoding='utf-8'))
for e in full:
    if e['year'] in (2017, 2018):
        for s in e['sections']:
            if '选词' in s.get('title',''):
                t = s['passage']
                # 去掉 "You may not use..." 结尾的 Directions 残留
                i = t.find('word bank more than once.')
                if i >= 0:
                    s['passage'] = t[i+len('word bank more than once.'):].strip()
                    print(e['year'], '->', s['passage'][:60])
json.dump(full, open(p,'w',encoding='utf-8'), ensure_ascii=False, indent=1)

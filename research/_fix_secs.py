# -*- coding: utf-8 -*-
import json, re, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
p = 'backend/app/data/exam_full_zj.json'
full = json.load(open(p, encoding='utf-8'))
for e in full:
    if e['year'] in (2017, 2018):
        for s in e['sections'][4:7]:
            t = s.get('passage', '')
            if not t: continue
            # 从 Directions 之后正文开始：找最后一个 "Answer Sheet." 之后
            i = t.rfind('Answer Sheet.')
            if i >= 0:
                body = t[i+len('Answer Sheet.'):].strip()
                if len(body) > 80:
                    s['passage'] = body
                    print(e['year'], s['title'][:20], '->', body[:60].replace(chr(10),' '))
            else:
                # 无 Answer Sheet，去掉开头 Directions 行
                j = t.find('Directions:')
                if j >= 0:
                    s['passage'] = t[j+len('Directions:'):].strip()
json.dump(full, open(p,'w',encoding='utf-8'), ensure_ascii=False, indent=1)
print('done')

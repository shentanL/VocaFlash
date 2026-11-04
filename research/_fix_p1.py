# -*- coding: utf-8 -*-
import json, re, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
p = 'backend/app/data/exam_full_zj.json'
full = json.load(open(p, encoding='utf-8'))
for e in full:
    if e['year'] in (2017, 2018):
        s0 = e['sections'][0]
        t = s0['passage']
        # 导航/Directions 清除：保留最后一个 "Answer Sheet." 之后的内容（正文起点）
        # 更通用：找 "blacken the corresponding letter on The Answer Sheet." 或 "The Answer Sheet."
        for kw in ['blacken the corresponding letter on The Answer Sheet.',
                   'blacken the corresponding letter on the Answer Sheet.',
                   'on The Answer Sheet.', 'on the Answer Sheet.']:
            i = t.rfind(kw)
            if i >= 0:
                body = t[i+len(kw):].strip()
                if len(body) > 100:
                    s0['passage'] = body
                    print(e['year'], '清理后 passage head:', body[:80])
                    break
        else:
            print(e['year'], '未找到锚点，head:', t[:80])
json.dump(full, open(p,'w',encoding='utf-8'), ensure_ascii=False, indent=1)

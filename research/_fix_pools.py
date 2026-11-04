# -*- coding: utf-8 -*-
import json, re, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
p = 'backend/app/data/exam_full_zj.json'
full = json.load(open(p, encoding='utf-8'))

def extract_banked(year):
    t = open(f'research/aipta_{year}.txt', encoding='utf-8').read()
    banked = t.find('Section B Banked Cloze')
    p2 = t.find('Part Ⅱ Integrated Testing')
    seg = t[banked:p2]
    # 选项区从 "A. " 开始，严格按行匹配 A-O
    i = seg.find('\nA. ')
    if i < 0: i = seg.find('A. ')
    optseg = seg[i:]
    opts = re.findall(r'^([A-O])\.\s*(.+)$', optseg, re.M)
    return [{"key": k, "text": v.strip()} for k, v in opts][:15]

def extract_q7(year):
    t = open(f'research/aipta_{year}.txt', encoding='utf-8').read()
    f2 = t.find('Format Ⅱ')
    banked = t.find('Section B Banked Cloze')
    seg = t[f2:banked]
    i = seg.find('\nA. ')
    if i < 0: i = seg.find('A. ')
    optseg = seg[i:]
    opts = re.findall(r'^([A-G])\.\s*(.+)$', optseg, re.M)
    return [{"key": k, "text": v.strip()} for k, v in opts][:7]

for e in full:
    y = e['year']
    if y in (2017,2018,2019,2020,2021,2022,2023):
        for s in e['sections']:
            if '七选五' in s.get('title',''):
                s['options'] = extract_q7(y)
                keys = [o['key'] for o in s['options']]
                print(y, '七选五池:', len(s['options']), keys)
                # 题目答案合法性
                for q in s['questions']:
                    if q.get('answer') not in keys and q.get('answer'):
                        print(f"  {y} 七选五题{q['no']} answer {q['answer']} 不在池内")
            if '选词' in s.get('title',''):
                s['options'] = extract_banked(y)
                keys = [o['key'] for o in s['options']]
                print(y, '选词池:', len(s['options']), keys)
                for q in s['questions']:
                    if q.get('answer') not in keys and q.get('answer'):
                        print(f"  {y} 选词题{q['no']} answer {q['answer']} 不在池内")

json.dump(full, open(p,'w',encoding='utf-8'), ensure_ascii=False, indent=1)
print('saved')

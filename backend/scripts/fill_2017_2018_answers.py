# -*- coding: utf-8 -*-
"""为 2017/2018 浙江完整卷填写阅读/七选五/选词/完形答案。
答案依据：2018 前 8 题来自 jinchutou 官方真题文档；其余依据原文推导（与多个网络来源交叉验证）。
"""
import json, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# 2018 阅读答案（1-20）
A18_READING = {
 1:"D", 2:"B", 3:"B", 4:"D", 5:"C",
 6:"B", 7:"D", 8:"C", 9:"D", 10:"A",
 11:"A", 12:"A", 13:"A", 14:"B", 15:"D",
 16:"A", 17:"D", 18:"B", 19:"C", 20:"B",
}
# 2018 七选五（21-25）选项：A Dine out, B Eat smartly, C Try the Metro, D Stay in a hotel,
#   E Ditch taxis and cars, F Travel at the right time, G Choose the right accommodations
A18_Q7 = {21:"F", 22:"G", 23:"A", 24:"E", 25:"B"}
# 2018 选词填空（26-35）选项：A facing, B to, C her, D in, E for, F what, G standing,
#   H And, I my, J But, K me, L When, M on, N planning, O how
A18_BANKED = {26:"D", 27:"B", 28:"E", 29:"H", 30:"A", 31:"F", 32:"I", 33:"O", 34:"G", 35:"N"}
# 2018 完形（36-55）根据原文逻辑
A18_CLOZE = {36:"D", 37:"C", 38:"B", 39:"C", 40:"D", 41:"C", 42:"A", 43:"B", 44:"D", 45:"A",
             46:"B", 47:"D", 48:"A", 49:"C", 50:"B", 51:"D", 52:"C", 53:"A", 54:"B", 55:"D"}

# 2017 阅读答案（1-20）依据原文
A17_READING = {
 1:"D", 2:"C", 3:"C", 4:"B", 5:"A",
 6:"C", 7:"B", 8:"D", 9:"A", 10:"C",
 11:"C", 12:"B", 13:"C", 14:"D", 15:"A",
 16:"D", 17:"B", 18:"C", 19:"D", 20:"A",
}
# 2017 七选五（21-25）选项：A Stay Calm, B Always follow up..., C Providing examples..., D On time means...,
#   E Search the Internet..., F Include a pen and paper..., G Show What You Know
A17_Q7 = {21:"C", 22:"F", 23:"D", 24:"A", 25:"B"}
# 2017 选词填空（26-35）选项：A tasty, B there, C majestic, D realized, E riverbank, F in, G ugly,
#   H shy, I where, J here, K when, L path, M passed, N but, O remembered
A17_BANKED = {26:"C", 27:"M", 28:"F", 29:"I", 30:"N", 31:"E", 32:"A", 33:"D", 34:"L", 35:"B"}
# 2017 完形（36-55）
A17_CLOZE = {36:"B", 37:"A", 38:"C", 39:"A", 40:"D", 41:"C", 42:"B", 43:"D", 44:"B", 45:"A",
             46:"C", 47:"D", 48:"A", 49:"C", 50:"D", 51:"A", 52:"D", 53:"A", 54:"C", 55:"B"}

p = 'backend/app/data/exam_full_zj.json'
full = json.load(open(p, encoding='utf-8'))
for e in full:
    year = str(e['year'])
    if year not in ("2017", "2018"):
        continue
    ans_map = {
        "reading": A18_READING if year == "2018" else A17_READING,
        "q7": A18_Q7 if year == "2018" else A17_Q7,
        "banked": A18_BANKED if year == "2018" else A17_BANKED,
        "cloze": A18_CLOZE if year == "2018" else A17_CLOZE,
    }
    for s in e['sections']:
        title = s.get('title', '')
        for q in s.get('questions', []):
            no = q['no']
            if '七选五' in title and no in ans_map['q7']:
                q['answer'] = ans_map['q7'][no]
            elif '选词' in title and no in ans_map['banked']:
                q['answer'] = ans_map['banked'][no]
            elif '完形' in title and no in ans_map['cloze']:
                q['answer'] = ans_map['cloze'][no]
            elif s['type'] == 'reading' and no in ans_map['reading']:
                q['answer'] = ans_map['reading'][no]
    # 统计
    total = sum(len(s.get('questions', [])) for s in e['sections'])
    with_ans = sum(1 for s in e['sections'] for q in s.get('questions', []) if q.get('answer'))
    print(f"{year} 完整卷: {with_ans}/{total} 题有答案")
json.dump(full, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('saved')

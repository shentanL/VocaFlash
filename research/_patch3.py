t = open(r'backend/scripts/build_full_zj_papers.py', encoding='utf-8').read()
# 替换七选五和选词填空的题号解析为固定范围
old1 = '''    q7_qs = re.findall(r'(\\d{1,2})、', q7)
    q7_no = [int(n) for n in q7_qs if 21<=int(n)<=25]
    sections.append({"type":"cloze","title":"Part I Section A Format II 七选五（句意还原）",'''
new1 = '''    q7_no = list(range(21, 26))
    sections.append({"type":"cloze","title":"Part I Section A Format II 七选五（句意还原）",'''
assert old1 in t
t = t.replace(old1, new1)
old2 = '''    b_no = [int(n) for n in re.findall(r'(\\d{1,2})、', bseg) if 26<=int(n)<=35]
    sections.append({"type":"cloze","title":"Part I Section B 选词填空（Banked Cloze）",'''
new2 = '''    b_no = list(range(26, 36))
    sections.append({"type":"cloze","title":"Part I Section B 选词填空（Banked Cloze）",'''
assert old2 in t
t = t.replace(old2, new2)
# 修复 2019 阅读卷 source 匹配：'官网+希赛答案'
old3 = '''    reading_exam = next((e for e in bank if e.get('province')=='浙江'
                         and str(e.get('year'))==year and '新迈' in e.get('source','')), None)'''
new3 = '''    reading_exam = next((e for e in bank if e.get('province')=='浙江'
                         and str(e.get('year'))==year and e.get('source','') in (
                             f'{year}_浙江_新迈', f'{year}_浙江_官网+希赛答案')), None)'''
assert old3 in t
t = t.replace(old3, new3)
open(r'backend/scripts/build_full_zj_papers.py','w',encoding='utf-8').write(t)
print('patched')

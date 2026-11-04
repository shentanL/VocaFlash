# -*- coding: utf-8 -*-
p = r'backend/scripts/build_full_zj_papers.py'
t = open(p, encoding='utf-8').read()

old = '''    # tail: 最后一个选项文本中，如果还有多余内容（下一篇正文），截取
    tail = ""
    if opts and len(parts) >= 2:
        last = parts[-1]
        # 找正文起点：选项文本结尾通常无换行，正文紧跟
        # 简单策略：若最后文本含换行且换行后是大写长句，则 tail = 换行后内容
        nl = last.find('\\n')
        if nl >= 0:
            after = last[nl+1:].strip()
            if len(after) > 40:
                opts[parts[-2]] = last[:nl].strip()
                tail = after
    return opts, question, tail'''
new = '''    # tail: 选项区之后残留的内容 = 下一篇正文（aipta 结构：题目选项后紧跟下一篇 passage 正文）
    tail = ""
    if opts:
        # 用选项正则重新定位最后一个选项的结束位置
        last_m = None
        for mm in re.finditer(r'[A-D][．.]\\s*', optseg):
            last_m = mm
        if last_m:
            tail = optseg[last_m.end():].strip()
    return opts, question, tail'''
assert old in t
t = t.replace(old, new)
open(p, 'w', encoding='utf-8').write(t)
print('build8 patched')

# -*- coding: utf-8 -*-
p = r'backend/scripts/build_full_zj_papers.py'
t = open(p, encoding='utf-8').read()
# 阅读题选项解析：要求选项在行首
old = '''            opts_m = list(re.finditer(r'([A-D])[．.](.*?)(?=[A-D][．.]|\\Z)', body, re.S))
            opts = [(mm.group(1), mm.group(2)) for mm in opts_m]
            question = re.sub(r'[A-D][．.].*', '', body).strip()'''
new = '''            opts_m = list(re.finditer(r'(?:^|\\n)([A-D])[．.]\\s*(.*?)(?=(?:^|\\n)[A-D][．.]|\\Z)', body, re.S))
            opts = [(mm.group(1), mm.group(2)) for mm in opts_m]
            question = re.sub(r'(?:^|\\n)[A-D][．.].*', '', body).strip()'''
assert old in t
t = t.replace(old, new)
# 完形选项同样
old2 = '''        opts = re.findall(r'([A-D])[．.](.*?)(?=[A-D][．.]|\\Z)', body, re.S)'''
new2 = '''        opts = re.findall(r'(?:^|\\n)([A-D])[．.]\\s*(.*?)(?=(?:^|\\n)[A-D][．.]|\\Z)', body, re.S)'''
assert old2 in t
t = t.replace(old2, new2)
open(p, 'w', encoding='utf-8').write(t)
print('build6 patched')

# -*- coding: utf-8 -*-
p = r'backend/frontend/assets/wrongs.js'
t = open(p, encoding='utf-8').read()
old = '''+ icon("book", 13) + " 题目原文/材料 <span class="ctx-arrow">▾</span></button>"'''
new = '''+ icon("book", 13) + " 题目原文/材料 <span class='ctx-arrow'>▾</span></button>"'''
assert old in t
t = t.replace(old, new)
open(p, 'w', encoding='utf-8', newline='').write(t)
print('fixed')

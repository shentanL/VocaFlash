# -*- coding: utf-8 -*-
p = r'backend/frontend/assets/index.js'
t = open(p, encoding='utf-8').read()
old = 'icon("heart", 14) + " 这儿没有老师骂你。8 个阶段，一次只做一件事；错了只进本子不挨骂，错了才长分。</div>\')'
new = 'icon("heart", 14) + " 这儿没有老师骂你。8 个阶段，一次只做一件事；错了只进本子不挨骂，错了才长分。</div>")'
assert old in t
t = t.replace(old, new)
open(p, 'w', encoding='utf-8', newline='').write(t)
print('fixed')

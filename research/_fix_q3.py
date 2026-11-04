# -*- coding: utf-8 -*-
p = r'backend/frontend/assets/index.js'
t = open(p, encoding='utf-8').read()
# 恢复误伤的 dots.push 行
old = '''      dots.push('<i class="q-dot' + (i < progress ? " on" : "") + '"></i>");'''
new = '''      dots.push('<i class="q-dot' + (i < progress ? " on" : "") + '"></i>');'''
assert old in t
t = t.replace(old, new)
# 检查另外两处是否正确
print("welcomeSkip行:", "先逛逛，不测</button>\")" in t)
print("今日无待办行:", "今日无待办</span>\")" in t)
open(p, 'w', encoding='utf-8', newline='').write(t)
print('fixed')

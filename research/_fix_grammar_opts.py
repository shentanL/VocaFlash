# -*- coding: utf-8 -*-
p = r'backend/frontend/assets/practice.js'
t = open(p, encoding='utf-8').read()
old = '''    const isBanked = kind === "exam" && examFmt === "banked";
    const isChoice = kind === "exam" && !isBanked && q.options && Object.keys(q.options).length > 0;'''
new = '''    const isBanked = kind === "exam" && examFmt === "banked";
    // 语法与真题阅读/完形都是四选一；仅真题自评（saq/翻译/写作）没有选项
    const isChoice = !isBanked && q.options && Object.keys(q.options).length > 0;'''
assert old in t
t = t.replace(old, new)
# isSelf 也需要修正：语法模式不是 self
old2 = '''    const isSelf = kind === "exam" && !isBanked && !isChoice;'''
new2 = '''    const isSelf = kind === "exam" && !isBanked && !isChoice;'''
assert old2 in t
open(p, 'w', encoding='utf-8', newline='').write(t)
print('fixed isChoice')

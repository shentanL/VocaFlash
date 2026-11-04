# -*- coding: utf-8 -*-
p = r'backend/frontend/assets/index.js'
t = open(p, encoding='utf-8').read()
# 单词卡数字语义清晰：说明是"本次会话"
old = '''      + (hasWords ? ' <span class="pill blue">复习 ' + revN + " · 新 " + newWordN + "</span>" : ' <span class="pill">今日无待办</span>')'''
new = '''      + (hasWords ? ' <span class="pill blue">本次：复习 ' + revN + " · 新 " + newWordN + "</span>" : ' <span class="pill">今日无待办</span>')'''
assert old in t
t = t.replace(old, new)
open(p, 'w', encoding='utf-8', newline='').write(t)
print('wordcard label fixed')

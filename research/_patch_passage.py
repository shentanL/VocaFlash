# -*- coding: utf-8 -*-
p = r'backend/frontend/assets/practice.js'
t = open(p, encoding='utf-8').read()
# renderQuestion 内改用全局 examPassage（nextQ 无参调用也能显示 passage）
old = '''      + (meta && meta.passage ? '<div class="card mb14"><div class="card-title card-pad" style="padding-bottom:0;margin-bottom:6px">'
        + icon("book", 15) + (isBanked ? "短文（空格处作答）" : "阅读原文") + "</div><div class='q-passage'>"
        + renderPassageHTML(meta.passage, q.no) + "</div></div>" : "")'''
new = '''      + (examPassage ? '<div class="card mb14"><div class="card-title card-pad" style="padding-bottom:0;margin-bottom:6px">'
        + icon("book", 15) + (isBanked ? "短文（空格处作答）" : "阅读原文") + "</div><div class='q-passage'>"
        + renderPassageHTML(examPassage, q.no) + "</div></div>" : "")'''
assert old in t
t = t.replace(old, new)
open(p, 'w', encoding='utf-8', newline='').write(t)
print('passage patched')

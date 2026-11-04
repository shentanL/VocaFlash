# -*- coding: utf-8 -*-
p = r'backend/frontend/assets/index.js'
t = open(p, encoding='utf-8').read()
old = '''      + '<a class="btn btn-primary" id="startStage" href="' + esc(curStage.href || "/practice?tab=exam") + '">' + icon("play", 15) + "开始今日任务</a>"'''
new = '''      + '<a class="btn btn-primary" id="startStage" href="' + esc(curStage.deep_link || curStage.href || "/practice?tab=exam") + '">' + icon("play", 15) + "开始今日任务</a>"'''
assert old in t
t = t.replace(old, new)
open(p, 'w', encoding='utf-8', newline='').write(t)
print('index deep_link patched')

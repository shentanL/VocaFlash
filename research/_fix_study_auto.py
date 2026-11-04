# -*- coding: utf-8 -*-
p = r'backend/frontend/assets/study.js'
t = open(p, encoding='utf-8').read()
old = '''  // URL 带 deck/mode 参数（首页 CTA 直达）→ 自动开始
  if (qs.get("deck") || qs.get("mode")) startSession(mode);
  else renderEntry();'''
new = '''  // URL 带 auto=1（首页主任务 CTA 一键直达）→ 自动开始；普通导航仍先进入口页
  if (qs.get("auto") === "1" && (qs.get("deck") || qs.get("mode"))) startSession(mode);
  else renderEntry();'''
assert old in t
t = t.replace(old, new)
open(p, 'w', encoding='utf-8', newline='').write(t)
print('study auto gated')

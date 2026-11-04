# -*- coding: utf-8 -*-
p = r'backend/app/routers/path.py'
t = open(p, encoding='utf-8').read()
# L5 阅读
old = '''     "href": "/practice?tab=exam", "deep_link": "/practice?tab=exam", "icon": "grad", "tone": "tone-blue"},'''
new = '''     "href": "/practice?tab=exam", "deep_link": "/practice?tab=exam&source=2025_浙江_官方完整卷&section=0", "icon": "grad", "tone": "tone-blue"},'''
assert old in t
t = t.replace(old, new)
# L6 完形
old = '''     "href": "/practice?tab=exam", "deep_link": "/practice?tab=exam", "icon": "grid", "tone": "tone-green"},'''
new = '''     "href": "/practice?tab=exam", "deep_link": "/practice?tab=exam&source=2025_浙江_官方完整卷&section=6", "icon": "grid", "tone": "tone-green"},'''
assert old in t
t = t.replace(old, new)
# L7 翻译写作
old = '''     "href": "/practice?tab=exam", "deep_link": "/practice?tab=exam", "icon": "pencil", "tone": "tone-gold"},'''
new = '''     "href": "/practice?tab=exam", "deep_link": "/practice?tab=exam&source=2025_浙江_官方完整卷&section=8", "icon": "pencil", "tone": "tone-gold"},'''
assert old in t
t = t.replace(old, new)
# L8 真题冲刺：直达最新卷列表即可（保留 tab=exam）
open(p, 'w', encoding='utf-8').write(t)
print('stages2 patched')

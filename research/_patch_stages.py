# -*- coding: utf-8 -*-
p = r'backend/app/routers/path.py'
t = open(p, encoding='utf-8').read()

# 给每个 STAGES 条目加 deep_link：一键直达任务起点（杜绝"点了还要自己找"）
pairs = [
    ('"href": "/pronounce", "icon": "mic", "tone": "tone-red"},',
     '"href": "/pronounce", "deep_link": "/pronounce", "icon": "mic", "tone": "tone-red"},'),
    ('"href": "/study?deck=zhuanshengben", "icon": "layers", "tone": "tone-blue"},',
     '"href": "/study?deck=zhuanshengben", "deep_link": "/study?deck=zhuanshengben&mode=normal&auto=1", "icon": "layers", "tone": "tone-blue"},'),
    ('"href": "/tutorials", "icon": "book", "tone": "tone-green"},',
     '"href": "/tutorials", "deep_link": "/tutorials?open=12", "icon": "book", "tone": "tone-green"},'),
    ('"href": "/vocab", "icon": "link", "tone": "tone-gold"},',
     '"href": "/vocab", "deep_link": "/vocab?tab=phrases", "icon": "link", "tone": "tone-gold"},'),
    ('"href": "/practice?tab=exam", "icon": "grad", "tone": "tone-blue"},',
     '"href": "/practice?tab=exam", "deep_link": "/practice?tab=exam", "icon": "grad", "tone": "tone-blue"},'),
    ('"href": "/practice?tab=exam", "icon": "grid", "tone": "tone-green"},',
     '"href": "/practice?tab=exam", "deep_link": "/practice?tab=exam", "icon": "grid", "tone": "tone-green"},'),
    ('"href": "/practice?tab=exam", "icon": "pencil", "tone": "tone-gold"},',
     '"href": "/practice?tab=exam", "deep_link": "/practice?tab=exam", "icon": "pencil", "tone": "tone-gold"},'),
    ('"href": "/practice?tab=exam", "icon": "trophy", "tone": "tone-red"},',
     '"href": "/practice?tab=exam", "deep_link": "/practice?tab=exam", "icon": "trophy", "tone": "tone-red"},'),
]
for old, new in pairs:
    assert old in t, "missing: " + old[:40]
    t = t.replace(old, new)

open(p, 'w', encoding='utf-8').write(t)
print('stages deep_link added')

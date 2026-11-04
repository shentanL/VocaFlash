# -*- coding: utf-8 -*-
import re
p = r'backend/frontend/assets/index.js'
t = open(p, encoding='utf-8').read()
# 找 "中文...</tag>') 双引号开头单引号结尾
pat = re.compile(r'"([^"\n]*?</(?:div|button|span|section|a|b|i|p)>)\'\)')
ms = list(pat.finditer(t))
print("待修:", len(ms))
for m in ms:
    print("  ", m.group(1)[-40:])
t2 = pat.sub(lambda m: '"' + m.group(1) + '")', t)
open(p, 'w', encoding='utf-8', newline='').write(t2)
print("done")

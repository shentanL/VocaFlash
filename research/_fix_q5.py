# -*- coding: utf-8 -*-
import re
p = r'backend/frontend/assets/index.js'
t = open(p, encoding='utf-8').read()
# 找所有双引号开头、以 </xxx>' 结尾的错误（中文内容 + 单引号收）
pat = re.compile(r'"([^"\n]*?[\u4e00-\u9fff][^"\n]*?</(?:div|button|span|section|p|h2|a|b|i|em)>)\'')
ms = list(pat.finditer(t))
print("待修:", len(ms))
for m in ms:
    print("  ...", m.group(1)[-30:])
t2 = pat.sub(lambda m: '"' + m.group(1) + '"', t)
open(p, 'w', encoding='utf-8', newline='').write(t2)
print("done")

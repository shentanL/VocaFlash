# -*- coding: utf-8 -*-
import re
p = r'backend/frontend/assets/index.js'
t = open(p, encoding='utf-8').read()
# 查找所有 "中文... </xxx>') 结尾（应为 "） 的坏模式：双引号字符串以 ') 结尾
# 模式: "内容</...>')  ->  "内容</...>")
bad = re.findall(r'"([^"\n]*?</(?:div|button|span|section|a|b|i)>)\'\\)', t)
print("坏结尾数:", len(bad))
for b in bad:
    print("  ", b[:50])
# 修复：把 "</xxx>') 改成 "</xxx>")  （双引号字符串）
t2 = re.sub(r'"([^"\n]*?</(?:div|button|span|section|a|b|i)>)\'\\)', r'"\1")', t)
# 修复单引号字符串误用：'...\') 已经是正确的就不动
open(p, 'w', encoding='utf-8', newline='').write(t2)
print('done')

# -*- coding: utf-8 -*-
import re
p = r'backend/frontend/assets/index.js'
t = open(p, encoding='utf-8').read()
# 错误模式：双引号开头，内容以 </tag> 结尾，然后直接 '）或 ' 加换行/分号/加号
# 匹配 "内容</tag>' 且前面有 + 拼接（说明这是双引号字符串误用单引号闭合）
# 更精确：找 "xxx</tag>' 后跟 ) 或 + 或换行后 +，但不是 '"></ 结构
bad = re.findall(r'"([^"\n]*?</(?:div|button|span|section|a|b|i|p|ol|li)>)\'(?=[\)\n+])', t)
print("错误数量:", len(bad))
for b in bad:
    print("  ...", b[-35:])
# 修复
t2 = re.sub(r'"([^"\n]*?</(?:div|button|span|section|a|b|i|p|ol|li)>)\'(?=[\)\n+])', r'"\1"', t)
open(p, 'w', encoding='utf-8', newline='').write(t2)
print("done")

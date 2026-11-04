# -*- coding: utf-8 -*-
import io, re
P = r"scripts\_gen_coach_js.py"
src = io.open(P, encoding="utf-8").read()
# 修复 + " xxx</div>' 结尾漏掉的双引号
new = re.sub(r'(\+ " [^"\n]*?</div>)\x27', r'\1"', src)
n = len(re.findall(r'\+ " [^"\n]*?</div>\x27', src))
print("patched lines:", n)
io.open(P, "w", encoding="utf-8", newline="\n").write(new)

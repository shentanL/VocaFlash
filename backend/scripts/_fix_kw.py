# -*- coding: utf-8 -*-
import io, re, subprocess, sys

GEN = r"scripts\_gen_coach_js.py"
BLK = r"scripts\_coach_block.js"
PY = sys.executable

# 1) 修复双引号 JS 字符串内嵌 class="..." 的问题
src = io.open(GEN, encoding="utf-8").read()
old = '+ " \u5173\u952e\u8bcd\uff08\u9996\u5b57\u6bcd\u63d0\u793a\uff09\uff1a<span class="coach-kw">"'
new = "+ ' \u5173\u952e\u8bcd\uff08\u9996\u5b57\u6bcd\u63d0\u793a\uff09\uff1a<span class=\\\"coach-kw\\\">'"
print("kw fix found:", old in src)
if old in src:
    src = src.replace(old, new, 1)
    io.open(GEN, "w", encoding="utf-8", newline="\n").write(src)

# 2) 扫描生成器里所有「+ " 文本 class=" 文本"」的双引号内嵌
for i, ln in enumerate(src.split("\n")):
    if '+ "' in ln and 'class="' in ln and '\\"' not in ln:
        print("SUSPECT line", i+1, ":", ln.strip()[:110])

# -*- coding: utf-8 -*-
import io, re
src = io.open(r"backend/frontend/assets/wrongs.js", encoding="utf-8").read()
i = src.index("function showOcrPreview")
j = src.index("  document.addEventListener(\"paste\"")
print("showOcrPreview chars", i, j, "len", j-i)
# print function start
print(src[i:i+1200])

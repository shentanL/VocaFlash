# -*- coding: utf-8 -*-
import io, glob
n = 0
for p in glob.glob(r"D:\远程传输\VocaFlash\backend\frontend\*.html"):
    s = io.open(p, encoding="utf-8").read()
    c = s.count("20260818f")
    if c:
        s = s.replace("20260818f", "20260818g")
        io.open(p, "w", encoding="utf-8", newline="\n").write(s)
        n += c
        print("bumped", p, "count", c)
print("total replacements:", n)

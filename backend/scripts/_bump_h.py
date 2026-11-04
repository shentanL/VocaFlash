# -*- coding: utf-8 -*-
import io, glob
n = 0
for p in glob.glob(r"D:\远程传输\VocaFlash\backend\frontend\*.html"):
    s = io.open(p, encoding="utf-8").read()
    c = s.count("20260818g")
    if c:
        s = s.replace("20260818g", "20260818h")
        io.open(p, "w", encoding="utf-8", newline="\n").write(s)
        n += c
print("bumped to h:", n)

# -*- coding: utf-8 -*-
import io, glob
n = 0
for p in glob.glob(r"D:\远程传输\VocaFlash\backend\frontend\*.html"):
    s = io.open(p, encoding="utf-8").read()
    c = s.count("20260818j")
    if c:
        s = s.replace("20260818j", "20260818k")
        io.open(p, "w", encoding="utf-8", newline="\n").write(s)
        n += c
print("bumped to k:", n)

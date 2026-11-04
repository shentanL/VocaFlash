# -*- coding: utf-8 -*-
"""bump 缓存版本 20260818n -> 20260818o"""
import io, glob, sys
sys.stdout.reconfigure(encoding="utf-8")
old = "20260818n"
new = "20260818o"
n = 0
for p in glob.glob("backend/frontend/*.html"):
    s = io.open(p, encoding="utf-8").read()
    if old in s:
        s = s.replace(old, new)
        io.open(p, "w", encoding="utf-8", newline="").write(s)
        n += 1
        print("bumped", p)
print("done, files:", n)

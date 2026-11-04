# -*- coding: utf-8 -*-
"""bump 缓存版本 20260818o -> 20260818p"""
import io, glob, sys
sys.stdout.reconfigure(encoding="utf-8")
old, new = "20260818o", "20260818p"
n = 0
for p in glob.glob("backend/frontend/*.html"):
    s = io.open(p, encoding="utf-8").read()
    if old in s:
        io.open(p, "w", encoding="utf-8", newline="").write(s.replace(old, new))
        n += 1
print("bumped", n)

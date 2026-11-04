# -*- coding: utf-8 -*-
import io
lines = io.open(r"scripts\_coach_block.js", encoding="utf-8").read().split("\n")
bad = 0
for i, ln in enumerate(lines):
    if ln.count('"') % 2 == 1:
        bad += 1
        print("ODD", i+1, repr(ln))
print("odd-quote lines:", bad)
for i, ln in enumerate(lines):
    if "cd-row" in ln:
        print("cd-row:", repr(ln))

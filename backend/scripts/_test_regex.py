# -*- coding: utf-8 -*-
import io, re
src = io.open(r"scripts\_gen_coach_js.py", encoding="utf-8").read()
lines = src.split("\n")
target = lines[225] if len(lines) > 225 else ""
print("target repr:", repr(target))
pat = re.compile(r"\+ \"([^\"\n]*?)'\s*$")
print("match:", pat.findall(target))
print("search:", pat.search(target))
# 也看看有没有 \r
print("has CR:", "\r" in target)

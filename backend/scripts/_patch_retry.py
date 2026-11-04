# -*- coding: utf-8 -*-
import io
P = r"scripts\_gen_coach_js.py"
src = io.open(P, encoding="utf-8").read()
old = 'nxt.classList.add(ok ? "" : "coach-retry");'
new = 'if (!ok) nxt.classList.add("coach-retry");'
n = src.count(old)
print("occurrences:", n)
src = src.replace(old, new)
io.open(P, "w", encoding="utf-8", newline="\n").write(src)

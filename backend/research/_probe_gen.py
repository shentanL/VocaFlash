# -*- coding: utf-8 -*-
import io
src = io.open(r"scripts\_gen_coach_js.py", encoding="utf-8").read()
for i, ln in enumerate(src.split("\n")):
    if "cd-row" in ln:
        print(i+1, repr(ln))

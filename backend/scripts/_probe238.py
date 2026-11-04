# -*- coding: utf-8 -*-
import io
lines = io.open(r"scripts\_coach_block.js", encoding="utf-8").read().split("\n")
for i in range(233, 243):
    print(i+1, repr(lines[i]))

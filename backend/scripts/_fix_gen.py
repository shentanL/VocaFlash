# -*- coding: utf-8 -*-
import io
P = r"scripts\_gen_coach_js.py"
src = io.open(P, encoding="utf-8").read()
fixes = [
    ('+ " \u5f00\u573a \u00b7 \u8fd9\u8282\u5176\u5b9e\u5f88\u7b80\u5355</span></div>\'',
     '+ " \u5f00\u573a \u00b7 \u8fd9\u8282\u5176\u5b9e\u5f88\u7b80\u5355</span></div>"'),
    ('+ " \u62c6\u9aa8\u67b6 \u00b7 \u4eba\u8bdd\u6a21\u578b</span></div>\'',
     '+ " \u62c6\u9aa8\u67b6 \u00b7 \u4eba\u8bdd\u6a21\u578b</span></div>"'),
    ('+ " \u4f8b\u53e5 \u00b7 \u70b9\u5587\u53ed\u542c</span></div>\'',
     '+ " \u4f8b\u53e5 \u00b7 \u70b9\u5587\u53ed\u542c</span></div>"'),
]
for old, new in fixes:
    if old in src:
        src = src.replace(old, new, 1)
        print("fixed:", new[:40])
    else:
        print("NOT FOUND:", old[:40])
io.open(P, "w", encoding="utf-8", newline="\n").write(src)

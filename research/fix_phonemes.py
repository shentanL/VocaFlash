# -*- coding: utf-8 -*-
import io
files = ["backend/frontend/assets/study.js", "backend/frontend/assets/vocab.js"]
for p in files:
    with io.open(p, encoding="utf-8") as f:
        s = f.read()
    old = "esc(p) + \"/</span>\""
    new = "esc(p.ipa) + \"/</span>\""
    n = s.count(old)
    s = s.replace(old, new)
    with io.open(p, "w", encoding="utf-8", newline="") as f:
        f.write(s)
    print(p, "replaced", n)

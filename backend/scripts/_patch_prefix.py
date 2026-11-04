# -*- coding: utf-8 -*-
import io
P = r"scripts\_gen_coach_js.py"
src = io.open(P, encoding="utf-8").read()
fixes = [
  ('const reviewKeyOf = (id) => "vf_tut_review_" + id;', 'const reviewKeyOf = (id) => "tut_review_" + id;'),
  ('store.get("vf_misconceptions", "{}")', 'store.get("misconceptions", "{}")'),
  ('store.set("vf_misconceptions", JSON.stringify(m))', 'store.set("misconceptions", JSON.stringify(m))'),
]
for old, new in fixes:
    n = src.count(old)
    print("replace", n, ":", old[:50])
    src = src.replace(old, new)
io.open(P, "w", encoding="utf-8", newline="\n").write(src)
print("done")

# -*- coding: utf-8 -*-
import io
def patch(path, pairs):
    p = "backend/frontend/assets/" + path
    s = io.open(p, encoding="utf-8").read()
    for old, new in pairs:
        n = s.count(old)
        s = s.replace(old, new)
        print(f"  {path}: {old} -> {new} x{n}")
    io.open(p, "w", encoding="utf-8", newline="").write(s)

patch("app.js", [('color = color || "var(--accent)";', 'color = color || "var(--green)";')])
patch("index.js", [
    ('id="dueNum" style="color:var(--primary)"', 'id="dueNum" style="color:var(--blue)"'),
    ('id="newNum" style="color:var(--ok)"', 'id="newNum" style="color:var(--green)"'),
    ('style="color:var(--accent)"', 'style="color:var(--yellow-edge)"'),
])
patch("practice.js", [
    ('(i <= diff ? "var(--accent)" : "var(--panel-3)")', '(i <= diff ? "var(--yellow-edge)" : "var(--panel-3)")'),
    ('style="color:var(--ok)"', 'style="color:var(--green)"'),
    ('style="color:var(--danger)"', 'style="color:var(--red)"'),
    ('style="color:var(--accent)"', 'style="color:var(--yellow-edge)"'),
])
patch("pronounce.js", [
    ('style="color:var(--danger);min-height:24px"', 'style="color:var(--red);min-height:24px"'),
    ('score >= 85 ? "var(--ok)" : score >= 60 ? "var(--warn)" : "var(--danger)"',
     'score >= 85 ? "var(--green)" : score >= 60 ? "var(--yellow)" : "var(--red)"'),
])
for f in ["tutorials.js", "vocab.js", "wrongs.js"]:
    patch(f, [
        ('border-color:var(--primary-deep)', 'border-color:var(--blue-edge)'),
        ('color:var(--primary)', 'color:var(--blue)'),
    ])
print("ALL PATCHED")

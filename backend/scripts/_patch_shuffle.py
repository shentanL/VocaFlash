# -*- coding: utf-8 -*-
import io
P = r"scripts\_gen_coach_js.py"
src = io.open(P, encoding="utf-8").read()
old = '''    const opts = c.options || {};
    const keys = Object.keys(opts);'''
new = '''    const opts = c.options || {};
    let keys = Object.keys(opts);
    // 洗牌：答案不固定在 A，跟做才像真检验
    for (let i = keys.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      const t = keys[i]; keys[i] = keys[j]; keys[j] = t;
    }'''
assert old in src
src = src.replace(old, new, 1)
io.open(P, "w", encoding="utf-8", newline="\n").write(src)
print("shuffle added")

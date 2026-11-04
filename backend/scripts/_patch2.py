# -*- coding: utf-8 -*-
import io
P = r"app\core\tutorial.py"
src = io.open(P, encoding="utf-8").read()
old = '''                    s = " ".join(alt)
                    if not _opt_has(pool, s):
                        pool.append(s)'''
new = '''                    s = " ".join(alt)
                    if _OPT_NONE in s:
                        continue
                    if not _opt_has(pool, s):
                        pool.append(s)'''
assert old in src
src = src.replace(old, new, 1)
io.open(P, "w", encoding="utf-8", newline="\n").write(src)
print("patched")

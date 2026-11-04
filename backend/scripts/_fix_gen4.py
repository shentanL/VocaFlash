# -*- coding: utf-8 -*-
import io, re
P = r"scripts\_gen_coach_js.py"
src = io.open(P, encoding="utf-8").read()
pat = re.compile("\\+ \"([^\"\n]*?</div>)'")
n = len(pat.findall(src))
src2 = pat.sub(lambda m: '+ "' + m.group(1) + '"', src)
print("patched lines:", n)
io.open(P, "w", encoding="utf-8", newline="\n").write(src2)

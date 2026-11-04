# -*- coding: utf-8 -*-
import io, re, subprocess, sys

GEN = r"scripts\_gen_coach_js.py"
BLK = r"scripts\_coach_block.js"
PY = sys.executable

for it in range(1, 12):
    src = io.open(GEN, encoding="utf-8").read()
    pat = re.compile(r"\+ \"([^\"\n]*?)'\s*$", re.M)
    n = len(pat.findall(src))
    if n:
        src = pat.sub(lambda m: '+ "' + m.group(1) + '"', src)
        io.open(GEN, "w", encoding="utf-8", newline="\n").write(src)
    subprocess.run([PY, r"scripts\_gen_coach_js.py"], check=True, capture_output=True)
    r = subprocess.run(["node", "--check", BLK], capture_output=True)
    if r.returncode == 0:
        print("NODE OK after", it, "iterations; last patched", n)
        break
    err = r.stderr.decode("utf-8", "replace")
    line = next((ln.strip() for ln in err.splitlines() if ".js:" in ln), "?")
    print("iter", it, "patched", n, "err@", line[:110])
else:
    print("FAILED after 11 iterations")

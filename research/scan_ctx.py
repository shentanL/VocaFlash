import io, re, glob
for p in glob.glob("backend/frontend/assets/*.js"):
    for i, line in enumerate(io.open(p, encoding="utf-8"), 1):
        if re.search(r"var\(--(accent|ok|primary|danger|warn)", line):
            print(f"{p.split('/')[-1]}:{i}: {line.strip()[:130]}")

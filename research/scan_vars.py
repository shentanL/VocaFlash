import io, re, glob
for p in glob.glob("backend/frontend/assets/*.js"):
    s = io.open(p, encoding="utf-8").read()
    vars = sorted(set(re.findall(r"var\((--[a-z0-9-]+)\)", s)))
    if vars:
        print(p.split("/")[-1], "->", " ".join(vars))

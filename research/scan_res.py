import io, re, glob
residual = {}
for p in glob.glob("backend/frontend/assets/*.js"):
    s = io.open(p, encoding="utf-8").read()
    for m in re.findall(r"var\(--(primary|primary-deep|accent|accent-hi|ok|ok-hi|danger|danger-edge|warn)(?:[^a-z0-9-])", s):
        residual.setdefault(m, []).append(p.split("/")[-1])
print("residual:", residual if residual else "NONE")

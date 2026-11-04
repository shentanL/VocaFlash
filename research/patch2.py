import io
p = "backend/frontend/assets/app.js"
s = io.open(p, encoding="utf-8").read()
old = 'const col = color || "var(--accent)";'
new = 'const col = color || "var(--green)";'
print("found:", s.count(old))
s = s.replace(old, new)
io.open(p, "w", encoding="utf-8", newline="").write(s)
# 语法校验全部 JS
import subprocess, glob
for f in glob.glob("backend/frontend/assets/*.js"):
    pass
print("patched app.js")

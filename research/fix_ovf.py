import io
p = "backend/frontend/assets/app.css"
s = io.open(p, encoding="utf-8").read()
old = "body {\n  background: var(--bg); color: var(--text);\n  font-family: var(--body); font-size: 15.5px; line-height: 1.6; min-height: 100vh;\n}"
new = "body {\n  background: var(--bg); color: var(--text);\n  font-family: var(--body); font-size: 15.5px; line-height: 1.6; min-height: 100vh;\n  overflow-x: hidden;\n}"
assert old in s
s = s.replace(old, new, 1)
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("body overflow-x hidden OK")

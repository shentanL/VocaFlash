import io
p = "backend/frontend/assets/app.css"
s = io.open(p, encoding="utf-8").read()
old = "html { -webkit-font-smoothing: antialiased; }"
new = "html { -webkit-font-smoothing: antialiased; overflow-x: hidden; }"
assert old in s
s = s.replace(old, new, 1)
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("html overflow-x hidden OK")

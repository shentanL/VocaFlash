import io
p = "backend/frontend/assets/app.css"
s = io.open(p, encoding="utf-8").read()
old = "  font-size: 15.5px; line-height: 1.6; min-height: 100vh;"
new = "  font-size: 15.5px; line-height: 1.6; min-height: 100vh; overflow-x: hidden;"
assert old in s
s = s.replace(old, new, 1)
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("body overflow-x hidden OK")

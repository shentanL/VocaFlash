import io
p = "backend/frontend/assets/cartoon.js"
s = io.open(p, encoding="utf-8").read()
old = '+ icon("x", 13) + "关闭</button>\''
new = '+ icon("x", 13) + "关闭</button>"'
print("found:", s.count(old))
s = s.replace(old, new, 1)
io.open(p, "w", encoding="utf-8", newline="").write(s)

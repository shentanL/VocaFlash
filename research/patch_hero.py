import io
p = "backend/frontend/assets/app.css"
s = io.open(p, encoding="utf-8").read()
old = ".hero { padding: 28px 28px 26px; position: relative; overflow: hidden; }"
new = ".hero { padding: 28px 130px 26px 28px; position: relative; overflow: hidden; }\n.hero .chips { max-width: calc(100% - 120px); }"
assert old in s
s = s.replace(old, new)
old2 = "@media (max-width: 640px) { .mascot { width: 64px; height: 64px; right: 16px; top: 12px; } }"
new2 = "@media (max-width: 640px) { .hero { padding: 24px 84px 22px 20px; } .hero .chips { max-width: calc(100% - 70px); } .mascot { width: 56px; height: 56px; right: 14px; top: 14px; } }"
assert old2 in s
s = s.replace(old2, new2)
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("hero padding patched")

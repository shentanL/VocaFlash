import io
p = "backend/frontend/assets/study.js"
s = io.open(p, encoding="utf-8").read()
old = " + (f.correct * 2 + 3) + ' XP</span>"
new = " + (f.correct * 2 + 3) + \" XP</span>\">"
# 正确 JS：+ " XP</span>" 且该 chips 行本身要闭合
print("found:", s.count(old))
s = s.replace(old, new, 1)
io.open(p, "w", encoding="utf-8", newline="").write(s)

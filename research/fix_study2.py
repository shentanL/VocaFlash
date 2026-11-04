import io
p = "backend/frontend/assets/study.js"
s = io.open(p, encoding="utf-8").read()
old = '+ (f.correct * 2 + 3) + " XP</span>">'
new = '+ (f.correct * 2 + 3) + " XP</span></div>"'
print("found:", s.count(old))
s = s.replace(old, new, 1)
io.open(p, "w", encoding="utf-8", newline="").write(s)

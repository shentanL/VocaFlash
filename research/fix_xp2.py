import io
p = "backend/frontend/assets/app.js"
s = io.open(p, encoding="utf-8").read()
old = '0 / " + str(DAILY_XP_GOAL) + "'
new = "0 / 30"
print("found:", s.count(old))
s = s.replace(old, new)
io.open(p, "w", encoding="utf-8", newline="").write(s)

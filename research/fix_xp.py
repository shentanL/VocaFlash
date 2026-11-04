import io
p = "backend/frontend/assets/app.js"
s = io.open(p, encoding="utf-8").read()
old = '+ \'<span class="num" id="navXP">0 / " + str(DAILY_XP_GOAL) + "</span>\''
new = '+ \'<span class="num" id="navXP">0 / 30</span>\''
print("found:", s.count(old))
s = s.replace(old, new)
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("fixed")

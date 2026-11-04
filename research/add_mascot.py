import io
# index.js: hero 加吉祥物
p = "backend/frontend/assets/index.js"
s = io.open(p, encoding="utf-8").read()
old = "+ '<section class=\"card hero\"><div class=\"flex-between flex-wrap\">'"
new = ("+ '<section class=\"card hero\">'\n"
       "+ '<img class=\"mascot\" src=\"/static/assets/mascot/duo.svg\" alt=\"VocaFlash 吉祥物\" aria-hidden=\"true\">'\n"
       "+ '<div class=\"flex-between flex-wrap\">'")
assert old in s, "index hero anchor not found"
s = s.replace(old, new)
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("index.js hero mascot OK")

# study.js: 庆祝页加猫头鹰
p2 = "backend/frontend/assets/study.js"
s2 = io.open(p2, encoding="utf-8").read()
old2 = "+ '<div class=\"cel-badge\" id=\"celBadge\">' + icon(\"check\", 40) + \"</div>\""
new2 = ("+ '<img src=\"/static/assets/mascot/duo.svg\" alt=\"\" aria-hidden=\"true\"'\n"
        "+ ' style=\"width:110px;height:110px;margin:0 auto 6px;display:block;animation:floaty 3.4s ease-in-out infinite\">'\n"
        "+ '<div class=\"cel-badge\" id=\"celBadge\">' + icon(\"check\", 40) + \"</div>\"")
assert old2 in s2, "study celebrate anchor not found"
s2 = s2.replace(old2, new2)
io.open(p2, "w", encoding="utf-8", newline="").write(s2)
print("study.js celebrate mascot OK")

import io
p = "backend/frontend/assets/app.js"
s = io.open(p, encoding="utf-8").read()
old = '+ \'<span class="xp-pill" id="navXPPill" title="今日 XP / 每日目标">\' + icon("zap", 13) + \'<span class="num" id="navXP">0 / 30</span> + \'<span class="xp-bar"><span id="navXPBar" style="width:0%"></span></span></span>\''
new = ("+ '<span class=\"xp-pill\" id=\"navXPPill\" title=\"今日 XP / 每日目标\">' + icon(\"zap\", 13)"
       " + '<span class=\"num\" id=\"navXP\">0 / 30</span>'"
       " + '<span class=\"xp-bar\"><span id=\"navXPBar\" style=\"width:0%\"></span></span></span>'")
print("found:", s.count(old))
s = s.replace(old, new, 1)
io.open(p, "w", encoding="utf-8", newline="").write(s)

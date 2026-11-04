import io

# ---------- study.js ----------
p = "backend/frontend/assets/study.js"
s = io.open(p, encoding="utf-8").read()
old = "      sfx.play(r.correct ? \"correct\" : \"wrong\");"
new = "      sfx.play(r.correct ? \"correct\" : \"wrong\");\n      if (r.correct) xp.add(2);"
assert s.count(old) >= 1
s = s.replace(old, new, 1)
# finish 时：xp 奖励 + 完成标记 + 庆祝页显示今日 XP
old2 = "    sfx.play(\"complete\");"
new2 = ("    sfx.play(\"complete\");\n"
        "    xp.add(3);\n"
        "    store.set(\"vf_study_today\", todayStr());")
assert old2 in s
s = s.replace(old2, new2, 1)
# 庆祝页加今日 XP 展示（streak 行后加 XP 徽章行）
old3 = "+ '<div class=\"dim fs13 mt8\">' + (f.streak_days > 0 ? \"连续打卡 \" + f.streak_days + \" 天 · \" : \"\") + \"明天同一时间，复习会自动等你</div>\""
new3 = old3 + "\n      + '<div class=\"chips mt14\" style=\"justify-content:center\"><span class=\"pill green\">' + icon(\"zap\", 13) + \" +\" + (f.correct * 2 + 3) + ' XP</span>"
assert old3 in s
s = s.replace(old3, new3, 1)
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("study.js XP OK")

# ---------- practice.js ----------
p2 = "backend/frontend/assets/practice.js"
s2 = io.open(p2, encoding="utf-8").read()
old = "      sfx.play(r.correct ? \"correct\" : \"wrong\");"
new = "      sfx.play(r.correct ? \"correct\" : \"wrong\");\n      if (r.correct) xp.add(2);\n      if (r.done) store.set(kind === \"grammar\" ? \"vf_grammar_today\" : \"vf_exam_today\", todayStr());"
assert s2.count(old) >= 1
s2 = s2.replace(old, new, 1)
io.open(p2, "w", encoding="utf-8", newline="").write(s2)
print("practice.js XP OK")

# ---------- pronounce.js ----------
p3 = "backend/frontend/assets/pronounce.js"
s3 = io.open(p3, encoding="utf-8").read()
old = "    if (score >= 85) { sfx.play(\"levelup\"); burstOn($(\"scoreNum\")); }"
new = ("    if (score >= 60) { xp.add(5); store.set(\"vf_pronounce_today\", todayStr()); }\n"
       "    if (score >= 85) { sfx.play(\"levelup\"); burstOn($(\"scoreNum\")); }")
assert old in s3
s3 = s3.replace(old, new, 1)
io.open(p3, "w", encoding="utf-8", newline="").write(s3)
print("pronounce.js XP OK")

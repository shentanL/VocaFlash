import io
p = "backend/frontend/assets/app.css"
s = io.open(p, encoding="utf-8").read()
old = ".mascot { position: absolute; right: 26px; top: 18px; width: 92px; height: 92px;\n  animation: floaty 3.4s ease-in-out infinite; filter: drop-shadow(0 8px 16px rgba(88,204,2,.3)); }"
new = ".mascot { position: absolute; right: 18px; top: 2px; width: 74px; height: 74px;\n  animation: floaty 3.4s ease-in-out infinite; filter: drop-shadow(0 6px 14px rgba(88,204,2,.3)); }"
assert old in s
s = s.replace(old, new, 1)
old2 = "@media (max-width: 640px) { .hero { padding: 24px 84px 22px 20px; } .hero .chips { max-width: calc(100% - 70px); } .mascot { width: 56px; height: 56px; right: 14px; top: 14px; } }"
new2 = "@media (max-width: 640px) { .mascot { width: 52px; height: 52px; right: 8px; top: 0; } }"
assert old2 in s
s = s.replace(old2, new2, 1)
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("mascot CSS adjusted")

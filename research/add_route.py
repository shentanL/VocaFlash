import io
# 1) main.py 加 cartoon 页面路由
p = "backend/app/main.py"
s = io.open(p, encoding="utf-8").read()
old = '        for _p in ("study", "practice", "tutorials", "vocab", "wrongs", "pronounce"):'
new = '        for _p in ("study", "practice", "tutorials", "vocab", "wrongs", "pronounce", "cartoon"):'
assert old in s
s = s.replace(old, new, 1)
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("main.py /cartoon route OK")

# 2) app.js 导航加美漫入口（放在 发音 后）
p2 = "backend/frontend/assets/app.js"
s2 = io.open(p2, encoding="utf-8").read()
old2 = '  { key: "pronounce", href: "/pronounce", label: "发音", ic: "mic" },\n];'
new2 = '  { key: "pronounce", href: "/pronounce", label: "发音", ic: "mic" },\n  { key: "cartoon", href: "/cartoon", label: "美漫", ic: "film" },\n];'
assert old2 in s2
s2 = s2.replace(old2, new2, 1)
io.open(p2, "w", encoding="utf-8", newline="").write(s2)
print("app.js nav OK")

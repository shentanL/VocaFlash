import io
p = "backend/frontend/assets/app.js"
s = io.open(p, encoding="utf-8").read()

# 1) 图标：map / lock 加到 ICON_PATHS（在 eye 图标后插入）
anchor = "  eye: '<path d=\"M2 12s3-7 10-7 10 7 10 7-3 7-10 7-10-7-10-7Z\"/><circle cx=\"12\" cy=\"12\" r=\"3\"/>',"
add = ("\n  map: '<polygon points=\"1 6 1 22 8 18 16 22 23 18 23 2 16 6 8 2 1 6\"/><line x1=\"8\" x2=\"8\" y1=\"2\" y2=\"18\"/><line x1=\"16\" x2=\"16\" y1=\"6\" y2=\"22\"/>',\n"
       "  lock: '<rect x=\"3\" y=\"11\" width=\"18\" height=\"11\" rx=\"2\"/><path d=\"M7 11V7a5 5 0 0 1 10 0v4\"/>',")
assert anchor in s, "icon anchor not found"
s = s.replace(anchor, anchor + add, 1)

# 2) todayStr() 全局函数（esc 工具后插入）
anchor2 = "function fmtDur(sec) {"
add2 = '''function todayStr() {
  const d = new Date();
  return d.getFullYear() + "-" + (d.getMonth() < 9 ? "0" : "") + (d.getMonth() + 1) + "-" + (d.getDate() < 10 ? "0" : "") + d.getDate();
}
'''
assert anchor2 in s, "fmtDur anchor not found"
s = s.replace(anchor2, add2 + anchor2, 1)

io.open(p, "w", encoding="utf-8", newline="").write(s)
print("app.js icons + todayStr OK")

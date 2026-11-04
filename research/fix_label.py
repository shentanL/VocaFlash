import io
p = "backend/frontend/assets/cartoon.js"
s = io.open(p, encoding="utf-8").read()
old = '''  function epLabel(ep) {
    const t = ep.title;
    const m = t.match(/[Ss]?(\\d{1,2})[_ .-]?[Ee]?(\\d{0,2})/);
    return m && (m[1] || m[2]) ? "S" + (m[1] || "0") + "E" + (m[2] || "0") : t.split("/").pop().replace(/\\.[^.]+$/, "");
  }'''
new = '''  function epLabel(ep) {
    const t = ep.title.split("/").pop().replace(/\\.[^.]+$/, "");
    const m = t.match(/[Ss](\\d{1,2})[_ .-]?[Ee](\\d{1,2})/);
    if (m) return "S" + m[1] + "E" + m[2];
    return t;
  }'''
assert old in s
s = s.replace(old, new, 1)
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("epLabel fixed")

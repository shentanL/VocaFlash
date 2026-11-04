import io
p = "backend/frontend/assets/cartoon.js"
s = io.open(p, encoding="utf-8").read()
old = '''  function epLabel(ep) {
    const t = ep.title.split("/").pop().replace(/\\.[^.]+$/, "");
    const m = t.match(/[Ss](\\d{1,2})[_ .-]?[Ee](\\d{1,2})/);
    if (m) return "S" + m[1] + "E" + m[2];
    const sp = t.match(/[Ss][Pp](\\d{1,2})/);
    if (sp) return "SP" + sp[1];
    return t;
  }'''
new = '''  function epLabel(ep) {
    const t = ep.title.split("/").pop().replace(/\\.[^.]+$/, "");
    const duo = t.match(/[Ss](\\d{1,2})[_ .-]?[Ee](\\d{1,2})[_ .-]?[Ee]?(\\d{1,2})/);
    if (duo && duo[3] && duo[3] !== duo[2]) return "S" + duo[1] + "E" + duo[2] + "-" + duo[3];
    const m = t.match(/[Ss](\\d{1,2})[_ .-]?[Ee](\\d{1,2})/);
    if (m) return "S" + m[1] + "E" + m[2];
    const sp = t.match(/[Ss][Pp](\\d{1,2})/);
    if (sp) return "SP" + sp[1];
    return t;
  }'''
assert old in s
s = s.replace(old, new, 1)
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("epLabel duo fix OK")

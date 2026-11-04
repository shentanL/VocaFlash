import io
p = "backend/frontend/assets/cartoon.js"
s = io.open(p, encoding="utf-8").read()
old = '''    const duo = t.match(/[Ss](\\d{1,2})[_ .-]?[Ee](\\d{1,2})[_ .-]?[Ee]?(\\d{1,2})/);
    if (duo && duo[3] && duo[3] !== duo[2]) return "S" + duo[1] + "E" + duo[2] + "-" + duo[3];
    const m = t.match(/[Ss](\\d{1,2})[_ .-]?[Ee](\\d{1,2})/);'''
new = '''    const duo = t.match(/[Ss](\\d{1,2})[_ .-]?[Ee](\\d{1,2})(?:[_ .-]?[Ee](\\d{1,2}))?$/);
    if (duo && duo[3]) return "S" + duo[1] + "E" + duo[2] + "-" + duo[3];
    const m = t.match(/[Ss](\\d{1,2})[_ .-]?[Ee](\\d{1,2})$/);'''
assert old in s
s = s.replace(old, new, 1)
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("epLabel regex fix OK")

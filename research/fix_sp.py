import io
# 1) 后端 _key：SP 特别篇排正片后
p = "backend/app/core/cartoon.py"
s = io.open(p, encoding="utf-8").read()
old = '''            def _key(e):
                import re
                m = re.findall(r"[Ss]?(\\d{1,2})[_ .-]?[Ee]?(\\d{0,2})", e["title"])
                nums = [int(x) for x in m[0] if x] if m else []
                while len(nums) < 2:
                    nums.append(0)
                return nums'''
new = '''            def _key(e):
                import re
                name = e["title"].split("/")[-1]
                m = re.search(r"[Ss](\\d{1,2})[_ .-]?[Ee](\\d{1,2})", name)
                if m:
                    return (int(m.group(1)), int(m.group(2)))
                sp = re.search(r"[Ss][Pp](\\d{1,2})", name)
                if sp:
                    return (999, int(sp.group(1)))  # 特别篇排正片后
                return (999, 999)'''
assert old in s
s = s.replace(old, new, 1)
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("backend _key SP fix OK")

# 2) 前端 epLabel：SP 显示 SPxx
p2 = "backend/frontend/assets/cartoon.js"
s2 = io.open(p2, encoding="utf-8").read()
old2 = '''  function epLabel(ep) {
    const t = ep.title.split("/").pop().replace(/\\.[^.]+$/, "");
    const m = t.match(/[Ss](\\d{1,2})[_ .-]?[Ee](\\d{1,2})/);
    if (m) return "S" + m[1] + "E" + m[2];
    return t;
  }'''
new2 = '''  function epLabel(ep) {
    const t = ep.title.split("/").pop().replace(/\\.[^.]+$/, "");
    const m = t.match(/[Ss](\\d{1,2})[_ .-]?[Ee](\\d{1,2})/);
    if (m) return "S" + m[1] + "E" + m[2];
    const sp = t.match(/[Ss][Pp](\\d{1,2})/);
    if (sp) return "SP" + sp[1];
    return t;
  }'''
assert old2 in s2
s2 = s2.replace(old2, new2, 1)
io.open(p2, "w", encoding="utf-8", newline="").write(s2)
print("frontend epLabel SP fix OK")

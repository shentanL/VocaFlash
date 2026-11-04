# -*- coding: utf-8 -*-
p = r'backend/frontend/assets/practice.js'
t = open(p, encoding='utf-8').read()
old = '''      const exams = d.exams.slice().sort((a, b) => {
        const az = a.province === "浙江" ? 0 : 1, bz = b.province === "浙江" ? 0 : 1;
        return az - bz || b.year - a.year;
      });'''
new = '''      const exams = d.exams.slice().sort((a, b) => {
        const az = a.province === "浙江" ? 0 : 1, bz = b.province === "浙江" ? 0 : 1;
        // 完整卷（题型全覆盖）优先于分题型卷
        const af = (a.title || "").includes("完整卷") ? 0 : 1, bf = (b.title || "").includes("完整卷") ? 0 : 1;
        return az - bz || af - bf || b.year - a.year;
      });'''
assert old in t
t = t.replace(old, new)
open(p, 'w', encoding='utf-8', newline='').write(t)
print('sort patched')

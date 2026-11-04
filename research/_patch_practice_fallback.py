# -*- coding: utf-8 -*-
p = r'backend/frontend/assets/practice.js'
t = open(p, encoding='utf-8').read()
old = '''      const wantSrc = qs.get("source"), wantSec = qs.get("section");
      if (wantSrc && wantSec !== null) {
        const target = exams.find((x) => x.source === wantSrc);
        if (target) {
          const idx = parseInt(wantSec, 10);
          showSections(target);
          if (!isNaN(idx) && target.sections[idx]) startExam(target.source, target.sections[idx].section_id);
        }
      }'''
new = '''      const wantSrc = qs.get("source"), wantSec = qs.get("section");
      if (wantSrc && wantSec !== null) {
        // 找不到指定卷时回退到最新的浙江完整卷（避免 404/白屏）
        let target = exams.find((x) => x.source === wantSrc);
        if (!target) target = exams.find((x) => (x.title || "").includes("完整卷"));
        if (target) {
          const idx = parseInt(wantSec, 10);
          if (!isNaN(idx) && target.sections[idx]) {
            showSections(target);
            startExam(target.source, target.sections[idx].section_id);
          }
        }
      }'''
assert old in t
t = t.replace(old, new)
open(p, 'w', encoding='utf-8', newline='').write(t)
print('practice fallback patched')

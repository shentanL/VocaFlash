# -*- coding: utf-8 -*-
p = r'backend/frontend/assets/path.js'
t = open(p, encoding='utf-8').read()
# 1) renderQ 里每个选项点击后，若已答完所有题则启用 dSubmit
old = '''      body.querySelectorAll(".opt").forEach((b) => {
        b.onclick = () => {
          answers[q.no] = b.dataset.k;
          body.querySelectorAll(".opt").forEach((x) => x.classList.toggle("correct", x === b));
          sfx.play("tap");
        };
      });'''
new = '''      body.querySelectorAll(".opt").forEach((b) => {
        b.onclick = () => {
          answers[q.no] = b.dataset.k;
          body.querySelectorAll(".opt").forEach((x) => x.classList.toggle("correct", x === b));
          // 严谨：答完所有题才解锁「看看我从哪开始」
          const doneAll = qs.every((q) => answers[q.no]);
          $("dSubmit").disabled = !doneAll;
          sfx.play("tap");
        };
      });'''
assert old in t
t = t.replace(old, new)
# 2) dNext 最后一题点"完成"时也走同一启用逻辑（兜底）
old2 = '''      $("dNext").onclick = () => {
        if (idx < qs.length - 1) { idx++; renderQ(); }
        else submit();
      };'''
new2 = '''      $("dNext").onclick = () => {
        if (idx < qs.length - 1) { idx++; renderQ(); }
        else {
          const doneAll = qs.every((q) => answers[q.no]);
          $("dSubmit").disabled = !doneAll;
          submit();
        }
      };'''
assert old2 in t
t = t.replace(old2, new2)
open(p, 'w', encoding='utf-8', newline='').write(t)
print('dsubmit fixed')

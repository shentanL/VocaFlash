# -*- coding: utf-8 -*-
p = r'backend/frontend/assets/practice.js'
t = open(p, encoding='utf-8').read()
# 1) renderExamHome 数据回调里支持直达：source/section URL 参数
old = '''      $("tabBody").innerHTML = html + "</div></div><div id='secZone'></div>";
      document.querySelectorAll("#examList .quick-card").forEach((el) => {
        el.onclick = () => showSections(exams.find((x) => x.source === el.dataset.src));
      });
    }).catch((e) => { $("tabBody").innerHTML = emptyState("alert", "加载失败", e.message); });'''
new = '''      $("tabBody").innerHTML = html + "</div></div><div id='secZone'></div>";
      document.querySelectorAll("#examList .quick-card").forEach((el) => {
        el.onclick = () => showSections(exams.find((x) => x.source === el.dataset.src));
      });
      // URL 直达：?tab=exam&source=<source>&section=<小节索引>（首页主任务一键直达，杜绝摆设）
      const wantSrc = qs.get("source"), wantSec = qs.get("section");
      if (wantSrc && wantSec !== null) {
        const target = exams.find((x) => x.source === wantSrc);
        if (target) {
          const idx = parseInt(wantSec, 10);
          showSections(target);
          if (!isNaN(idx) && target.sections[idx]) startExam(target.source, target.sections[idx].section_id);
        }
      }
    }).catch((e) => { $("tabBody").innerHTML = emptyState("alert", "加载失败", e.message); });'''
assert old in t
t = t.replace(old, new)
open(p, 'w', encoding='utf-8', newline='').write(t)
print('practice deeplink patched')

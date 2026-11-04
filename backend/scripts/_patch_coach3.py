# -*- coding: utf-8 -*-
"""part3: coachWrap 数据面板（掌握度/误概念Top3/距146）"""
import io

P = r"scripts\_gen_coach_js.py"
src = io.open(P, encoding="utf-8").read()

old = '''    el.innerHTML =
      '<div class="coach-wrap">' + coachStars(stars)
      + '<div class="cw-title">' + esc(msg) + "</div>"
      + '<div class="cw-stats">答对 ' + coach.correct + " / " + coach.total + " 题 · 最高连续答对 " + coach.best + " 次</div>"
      + '<div class="coach-summary">' + esc(c.summary) + "</div>"
      + (c.review ? '<div class="coach-review">' + icon("refresh", 14) + " " + esc(c.review) + "</div>" : "")'''
new = '''    const pct = coach.total ? Math.round(coach.correct / coach.total * 100) : 0;
    const misTop = misTopList(3);
    const doneN = coachDoneCount();
    const to146 = Math.round(46 + (146 - 46) * (doneN / 28));
    let misHtml = "";
    if (misTop.length) {
      misHtml = '<div class="cd-sec"><div class="cd-lab">' + icon("target", 13) + " 常错点 Top" + misTop.length + "</div>"
        + misTop.map((m) => '<div class="cd-tag"><span>' + esc(m.tag) + "</span><b>" + m.n + " 次</b></div>").join("")
        + "</div>";
    } else {
      misHtml = '<div class="cd-sec"><div class="cd-lab">' + icon("check", 13) + " 常错点</div>"
        + '<div class="cd-none">暂无记录，继续保持全对手感</div></div>';
    }
    el.innerHTML =
      '<div class="coach-wrap">' + coachStars(stars)
      + '<div class="cw-title">' + esc(msg) + "</div>"
      + '<div class="cw-stats">答对 ' + coach.correct + " / " + coach.total + " 题 · 最高连续答对 " + coach.best + " 次</div>"
      + '<div class="coach-summary">' + esc(c.summary) + "</div>"
      + (c.review ? '<div class="coach-review">' + icon("refresh", 14) + " " + esc(c.review) + "</div>" : "")
      + '<div class="coach-dash">'
      + '<div class="cd-row"><span>本篇掌握度</span><b>' + pct + "%</b></div>'
      + '<div class="pbar gold"><div style="width:' + pct + '%"></div></div>'
      + misHtml
      + '<div class="cd-sec"><div class="cd-lab">' + icon("trend", 13) + " 距 146 分（当前约 " + to146 + " 分）</div>'
      + '<div class="pbar gold"><div style="width:' + Math.round((to146 - 46) / 100 * 100) + '%"></div></div></div>'
      + "</div>"'''
assert old in src
src = src.replace(old, new, 1)

# 在 misTrack 后加 misTopList 与 coachDoneCount 辅助
old_anchor = '''  function misTrack(tag) {'''
add = '''  function misTopList(n) { return misTop(n); }
  function coachDoneCount() {
    let n = 0;
    for (let i = 1; i <= 28; i++) { if (isDone(i)) n++; }
    return n;
  }
'''
assert old_anchor in src
src = src.replace(old_anchor, add + old_anchor, 1)

io.open(P, "w", encoding="utf-8", newline="\n").write(src)
print("part3 patched")

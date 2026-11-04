# -*- coding: utf-8 -*-
"""在 _gen_coach_js.py 的 JS 模板中加入：误概念追踪 / 复习队列 / 数据面板"""
import io

P = r"scripts\_gen_coach_js.py"
src = io.open(P, encoding="utf-8").read()

# ---- 1) 在 coachKeyOf 行后插入工具函数 ----
old = '''  let coach = null;
  const coachKeyOf = (id) => "tut_coach_progress_" + id;
'''
new = '''  let coach = null;
  const coachKeyOf = (id) => "tut_coach_progress_" + id;
  /* 复习队列：答错的跟做/回译进队列，下次打开优先复习 */
  const reviewKeyOf = (id) => "vf_tut_review_" + id;
  function reviewLoad(id) { try { const v = JSON.parse(store.get(reviewKeyOf(id), "[]")); return Array.isArray(v) ? v : []; } catch (e) { return []; } }
  function reviewSave(id, arr) { store.set(reviewKeyOf(id), JSON.stringify(arr.slice(0, 20))); }
  function reviewCount(id) { return reviewLoad(id).length; }
  function reviewAdd(id, kind, card) {
    const arr = reviewLoad(id).filter((x) => x.q !== card.q);
    arr.push({ kind: kind, q: card.q, card: card });
    reviewSave(id, arr);
  }
  function reviewRemove(id, q) { reviewSave(id, reviewLoad(id).filter((x) => x.q !== q)); }
  /* 误概念统计：答错一次记一笔，用于数据面板 */
  function misTop(n) {
    try {
      const m = JSON.parse(store.get("vf_misconceptions", "{}")) || {};
      return Object.keys(m).map((k) => ({ tag: k, n: m[k] })).sort((a, b) => b.n - a.n).slice(0, n || 3);
    } catch (e) { return []; }
  }
  function misTrack(tag) {
    if (!tag) return;
    try {
      const m = JSON.parse(store.get("vf_misconceptions", "{}")) || {};
      m[tag] = (m[tag] || 0) + 1;
      store.set("vf_misconceptions", JSON.stringify(m));
    } catch (e) {}
  }
'''
assert old in src
src = src.replace(old, new, 1)

# ---- 2) launchCoach 构建步骤后，把复习队列项插到最前 ----
old = '''    if (!steps.length) return;
    coach = { d, steps, i: 0, streak: 0, best: 0, correct: 0, total: 0, retry: {} };'''
new = '''    if (!steps.length) return;
    // 复习队列优先：答错的先打
    const rev = reviewLoad(d.id);
    rev.forEach((r, ri) => {
      if (r && r.card && r.kind) {
        steps.unshift({ kind: r.kind, c: r.card, uid: "rev" + ri, retry: true, review: true });
      }
    });
    coach = { d, steps, i: 0, streak: 0, best: 0, correct: 0, total: 0, retry: {} };'''
assert old in src
src = src.replace(old, new, 1)

io.open(P, "w", encoding="utf-8", newline="\n").write(src)
print("part1 patched")

# -*- coding: utf-8 -*-
"""part2: coachFollow / coachProduce / coachWrap 增强"""
import io

P = r"scripts\_gen_coach_js.py"
src = io.open(P, encoding="utf-8").read()

# ---- coachFollow：答错显示标签+错因，记录误概念，进复习队列 ----
old_fb = '''        el.querySelectorAll(".coach-opt").forEach((x) => {
          x.disabled = true;
          if (opts[x.dataset.k] === c.answer) x.classList.add("correct");
          else if (x === b) x.classList.add("wrong");
        });
        sfx.play(ok ? "correct" : "wrong");
        if (ok && coach.streak >= 3) toast("连胜 " + coach.streak + "！", "gold", 1500);
        $("coachFb").appendChild(coachFb(ok,
          '<div class="flex" style="font-weight:800;gap:6px">' + icon(ok ? "check" : "x", 16)
          + (ok ? " 答对了！" : " 正确答案：" + esc(c.answer)) + "</div>"
          + (c.why ? '<div class="fb-row">' + esc(c.why) + "</div>" : "")));
        const nxt = coachBig(ok ? "下一口" : (s.retry ? "再试一次" : "下一口"), ok ? "arrowR" : "refresh");
        if (!ok) nxt.classList.add("coach-retry");
        nxt.onclick = () => {
          if (!ok) {
            if (s.retry) { coachNext(); return; }
            coach.retry[s.uid] = (coach.retry[s.uid] || 0) + 1;
            if (coach.retry[s.uid] < 2) {
              const pos = Math.min(coach.i + 3, coach.steps.length - 1);
              coach.steps.splice(pos, 0, { kind: "follow", c, uid: s.uid, retry: true });
            }
          }
          sfx.play("tap");
          coachNext();
        };'''
new_fb = '''        el.querySelectorAll(".coach-opt").forEach((x) => {
          x.disabled = true;
          if (opts[x.dataset.k] === c.answer) x.classList.add("correct");
          else if (x === b) x.classList.add("wrong");
        });
        sfx.play(ok ? "correct" : "wrong");
        if (ok && coach.streak >= 3) toast("连胜 " + coach.streak + "！", "gold", 1500);
        const mt = (c.meta || {})[b.dataset.k] || {};
        if (!ok) {
          if (mt.tag) misTrack(mt.tag);
          if (!s.review) reviewAdd(coach.d.id, "follow", c);
        } else if (s.review) {
          reviewRemove(coach.d.id, c.q);
        }
        let fbHtml = '<div class="flex" style="font-weight:800;gap:6px">' + icon(ok ? "check" : "x", 16)
          + (ok ? " 答对了！" : " 正确答案：" + esc(c.answer)) + "</div>";
        if (!ok && mt.tag) {
          fbHtml += '<div class="fb-row coach-mis">' + icon("target", 13) + " 你错在：" + esc(mt.tag) + "</div>"
            + (mt.why ? '<div class="fb-row dim">' + esc(mt.why) + "</div>" : "");
        }
        fbHtml += (c.why ? '<div class="fb-row">' + esc(c.why) + "</div>" : "");
        $("coachFb").appendChild(coachFb(ok, fbHtml));
        const nxt = coachBig(ok ? "下一口" : (s.retry ? "再试一次" : "下一口"), ok ? "arrowR" : "refresh");
        if (!ok) nxt.classList.add("coach-retry");
        nxt.onclick = () => {
          if (!ok) {
            if (s.retry || s.review) { coachNext(); return; }
            coach.retry[s.uid] = (coach.retry[s.uid] || 0) + 1;
            if (coach.retry[s.uid] < 2) {
              const pos = Math.min(coach.i + 3, coach.steps.length - 1);
              coach.steps.splice(pos, 0, { kind: "follow", c, uid: s.uid, retry: true });
            }
          }
          sfx.play("tap");
          coachNext();
        };'''
assert old_fb in src
src = src.replace(old_fb, new_fb, 1)

# ---- coachProduce：答错进复习队列，答对出队 ----
old_pr = '''      const v = normFill(inp.value);
      const ok = [c.answer].map(normFill).indexOf(v) >= 0;
      coach.total++;
      if (ok) { coach.streak++; coach.correct++; coach.best = Math.max(coach.best, coach.streak); }
      else { coach.streak = 0; }
      inp.disabled = true; go.disabled = true;
      sfx.play(ok ? "correct" : "wrong");'''
new_pr = '''      const v = normFill(inp.value);
      const ok = [c.answer].map(normFill).indexOf(v) >= 0;
      coach.total++;
      if (ok) { coach.streak++; coach.correct++; coach.best = Math.max(coach.best, coach.streak); }
      else { coach.streak = 0; }
      inp.disabled = true; go.disabled = true;
      if (!ok) { if (!s.review) reviewAdd(coach.d.id, "produce", c); }
      else if (s.review) { reviewRemove(coach.d.id, c.q); }
      sfx.play(ok ? "correct" : "wrong");'''
assert old_pr in src
src = src.replace(old_pr, new_pr, 1)

old_pr2 = '''      nxt.onclick = () => {
        if (!ok) {
          if (s.retry) { coachNext(); return; }
          coach.retry[s.uid] = (coach.retry[s.uid] || 0) + 1;
          if (coach.retry[s.uid] < 2) {
            const pos = Math.min(coach.i + 3, coach.steps.length - 1);
            coach.steps.splice(pos, 0, { kind: "produce", c, uid: s.uid, retry: true });
          }
        }
        sfx.play("tap");
        coachNext();
      };'''
new_pr2 = '''      nxt.onclick = () => {
        if (!ok) {
          if (s.retry || s.review) { coachNext(); return; }
          coach.retry[s.uid] = (coach.retry[s.uid] || 0) + 1;
          if (coach.retry[s.uid] < 2) {
            const pos = Math.min(coach.i + 3, coach.steps.length - 1);
            coach.steps.splice(pos, 0, { kind: "produce", c, uid: s.uid, retry: true });
          }
        }
        sfx.play("tap");
        coachNext();
      };'''
assert old_pr2 in src
src = src.replace(old_pr2, new_pr2, 1)

io.open(P, "w", encoding="utf-8", newline="\n").write(src)
print("part2 patched")

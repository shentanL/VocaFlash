# -*- coding: utf-8 -*-
"""生成带教模式 JS 源文件（供 node --check 校验后注入）"""
import io

js = r'''  /* ================= 带教模式 · 一屏一口全屏流（阶段一：体验层） ================= */
  let coach = null;
  const coachKeyOf = (id) => "tut_coach_progress_" + id;
  /* 复习队列：答错的跟做/回译进队列，下次打开优先复习 */
  const reviewKeyOf = (id) => "tut_review_" + id;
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
      const m = JSON.parse(store.get("misconceptions", "{}")) || {};
      return Object.keys(m).map((k) => ({ tag: k, n: m[k] })).sort((a, b) => b.n - a.n).slice(0, n || 3);
    } catch (e) { return []; }
  }
  function coachAiBtn(q, opts, your, correct) {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "btn btn-ghost coach-ai";
    b.innerHTML = icon("sparkles", 14) + "AI 讲这道题";
    b.onclick = async () => {
      b.disabled = true;
      b.innerHTML = icon("sparkles", 14) + "AI 讲解中…";
      try {
        const r = await apiPost("/api/ai/explain/wrong", {
          question: q, options: opts || null, your_answer: your, correct_answer: correct
        });
        const text = r.explain || r.text || r.answer || "";
        const div = document.createElement("div");
        div.className = "fb-panel mt8 coach-ai-out";
        div.innerHTML = '<div class="flex" style="font-weight:800;color:var(--primary);gap:6px">' + icon("sparkles", 14) + "AI 讲解</div>"
          + '<div class="mt6" style="white-space:pre-wrap">' + esc(text) + "</div>";
        $("coachFb").appendChild(div);
      } catch (e) {
        const div = document.createElement("div");
        div.className = "fb-panel bad mt8";
        div.innerHTML = esc(e.message || "AI 暂时不可用，先用上面的规则错因");
        $("coachFb").appendChild(div);
      }
    };
    $("coachFb").appendChild(b);
  }
  function misTopList(n) { return misTop(n); }
  function coachDoneCount() {
    let n = 0;
    for (let i = 1; i <= 28; i++) { if (isDone(i)) n++; }
    return n;
  }
  function misTrack(tag) {
    if (!tag) return;
    try {
      const m = JSON.parse(store.get("misconceptions", "{}")) || {};
      m[tag] = (m[tag] || 0) + 1;
      store.set("misconceptions", JSON.stringify(m));
    } catch (e) {}
  }

  function launchCoach(d) {
    if (coach) return;
    const steps = [];
    const kinds = ["hook", "model", "section", "rule", "example", "follow", "produce", "wrap"];
    d.cards.forEach((c) => { if (kinds.indexOf(c.type) >= 0) steps.push({ kind: c.type, c, uid: steps.length }); });
    if (!steps.length) return;
    // 复习队列优先：答错的先打
    const rev = reviewLoad(d.id);
    rev.forEach((r, ri) => {
      if (r && r.card && r.kind) {
        steps.unshift({ kind: r.kind, c: r.card, uid: "rev" + ri, retry: true, review: true });
      }
    });
    coach = { d, steps, i: 0, streak: 0, best: 0, correct: 0, total: 0, retry: {} };
    const saved = loadCoachProgress(d.id);
    if (saved && !isDone(d.id) && saved.i > 0 && saved.i < steps.length - 1) {
      coach.i = saved.i;
      toast("已恢复上次进度：第 " + (saved.i + 1) + " 步", "gold", 2000);
    }
    const root = document.createElement("div");
    root.className = "coach-root"; root.id = "coachRoot";
    root.innerHTML =
      '<div class="coach-top">'
      + '<button class="btn btn-ghost coach-exit" type="button">' + icon("x", 15) + '<span>退出</span></button>'
      + '<div class="coach-progress"><div class="cp-bar"><div class="cp-fill" id="cpFill"></div></div>'
      + '<span class="cp-text" id="cpText"></span></div>'
      + '<span class="coach-title" id="coachTitle"></span></div>'
      + '<div class="coach-body"><div class="coach-inner" id="coachInner"></div></div>'
      + '<div class="coach-bottom" id="coachBottom"></div>';
    document.body.appendChild(root);
    document.body.classList.add("coach-lock");
    root.querySelector(".coach-exit").onclick = () => closeCoach(false);
    $("coachTitle").textContent = d.title;
    saveCoachProgress();
    renderCoachStep();
  }
  function loadCoachProgress(id) {
    try { const v = JSON.parse(store.get(coachKeyOf(id), "null")); return v && typeof v.i === "number" ? v : null; }
    catch (e) { return null; }
  }
  function saveCoachProgress() {
    if (!coach) return;
    store.set(coachKeyOf(coach.d.id), JSON.stringify({ i: coach.i, ts: Date.now() }));
  }
  function closeCoach(finished) {
    if (!coach) return;
    if (finished) {
      const stars = coach.best >= 6 ? 3 : coach.best >= 4 ? 2 : coach.best >= 1 ? 1 : 0;
      store.set("tut_coach_" + coach.d.id, JSON.stringify({ stars, best: coach.best, correct: coach.correct, total: coach.total, ts: Date.now() }));
      store.set(coachKeyOf(coach.d.id), "");
    } else {
      saveCoachProgress();
    }
    const root = $("coachRoot");
    if (root) root.remove();
    document.body.classList.remove("coach-lock");
    coach = null;
    if (finished) { cleanup(); renderList(); }
  }
  function renderCoachStep() {
    if (!coach) return;
    const { steps, i } = coach;
    const total = steps.length;
    const pct = Math.round(i / Math.max(1, total - 1) * 100);
    $("cpFill").style.width = pct + "%";
    $("cpText").textContent = "第 " + (i + 1) + " / " + total + " 步 · 还剩 " + Math.max(0, total - i - 1) + " 步";
    const s = steps[i];
    const inner = $("coachInner");
    inner.innerHTML = '<div class="coach-card"></div>';
    const el = inner.firstChild;
    const bottom = $("coachBottom");
    bottom.innerHTML = "";
    if (s.kind === "hook") coachHook(s, el, bottom);
    else if (s.kind === "model") coachModel(s, el, bottom);
    else if (s.kind === "section") coachSection(s, el, bottom);
    else if (s.kind === "rule") coachRule(s, el, bottom);
    else if (s.kind === "example") coachExample(s, el, bottom);
    else if (s.kind === "follow") coachFollow(s, el, bottom);
    else if (s.kind === "produce") coachProduce(s, el, bottom);
    else if (s.kind === "wrap") coachWrap(s, el, bottom);
    saveCoachProgress();
    inner.scrollTop = 0;
  }
  function coachNext() {
    coach.i++;
    renderCoachStep();
  }
  function coachBig(label, ic, cls) {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "btn btn-primary coach-go" + (cls ? " " + cls : "");
    b.innerHTML = icon(ic || "arrowR", 17) + "<span>" + label + "</span>";
    return b;
  }
  function coachFb(ok, html) {
    const div = document.createElement("div");
    div.className = "fb-panel " + (ok ? "good" : "bad");
    div.innerHTML = html;
    return div;
  }
  function coachPad(label, sub) {
    const d = document.createElement("div");
    d.className = "coach-cc";
    d.innerHTML = (sub ? '<span class="coach-cc-sub">' + esc(sub) + "</span>" : "")
      + "<span>" + esc(label) + "</span>";
    return d;
  }
  function coachHook(s, el, bottom) {
    const c = s.c;
    el.innerHTML =
      '<div class="coach-kick"><span class="pill red">' + icon("heart", 13) + " 开场 · 这节其实很简单</span></div>"
      + (c.story ? '<div class="coach-story">' + esc(c.story) + "</div>" : "")
      + (c.from ? '<div class="coach-have">' + icon("check", 15) + '<div><div class="ch-lab">你已经会</div><div class="ch-txt">' + esc(c.from) + "</div></div></div>" : "")
      + (c.promise ? '<div class="coach-will">' + icon("flag", 15) + '<div><div class="ch-lab">看完这节你会</div><div class="ch-txt">' + esc(c.promise) + "</div></div></div>" : "");
    const b = coachBig("开始学", "play", "coach-cta");
    b.onclick = () => { sfx.play("tap"); coachNext(); };
    bottom.appendChild(b);
  }
  function coachModel(s, el, bottom) {
    const c = s.c;
    el.innerHTML =
      '<div class="coach-kick"><span class="pill blue">' + icon("layers", 13) + " 拆骨架 · 人话模型</span></div>"
      + (c.analogy ? '<div class="coach-analogy">' + esc(c.analogy) + "</div>" : "")
      + (c.skeleton ? '<div class="coach-skeleton"><div class="cs-lab">拼装机模板</div><div class="cs-main">' + esc(c.skeleton) + "</div></div>" : "")
      + (c.mnemonic ? '<div class="coach-mn">' + icon("zap", 14) + " 口诀：" + esc(c.mnemonic) + "</div>" : "");
    const b = coachBig("明白了，继续", "arrowR");
    b.onclick = () => { sfx.play("tap"); coachNext(); };
    bottom.appendChild(b);
  }
  function coachSection(s, el, bottom) {
    const c = s.c;
    el.innerHTML =
      '<div class="coach-sec"><div class="cs-num">' + esc(c.num) + "</div>"
      + '<div class="cs-title">' + esc(c.title) + "</div>"
      + '<div class="cs-sub">这一口，只讲一件事</div></div>';
    const b = coachBig("开始这一节", "play");
    b.onclick = () => { sfx.play("tap"); coachNext(); };
    bottom.appendChild(b);
  }
  function coachRule(s, el, bottom) {
    const c = s.c;
    el.innerHTML =
      '<div class="coach-kick"><span class="pill blue">要点</span></div>'
      + '<div class="coach-rule">' + esc(c.content) + "</div>";
    const b = coachBig("懂了，看例句", "arrowR");
    b.onclick = () => { sfx.play("tap"); coachNext(); };
    bottom.appendChild(b);
  }
  function coachExample(s, el, bottom) {
    const c = s.c;
    el.innerHTML =
      '<div class="coach-kick"><span class="pill gold">例句 · 点喇叭听</span></div>'
      + '<div class="coach-ex"><div class="ce-en">' + coachHl(c.en, c.hl) + "</div>"
      + (c.cn ? '<div class="ce-cn">' + esc(c.cn) + "</div>" : "")
      + (c.note ? '<div class="ce-note">' + icon("bulb", 13) + " " + esc(c.note) + "</div>" : "")
      + '<button class="btn btn-ghost ce-listen" type="button">' + icon("volume", 15) + "听这句</button></div>";
    el.querySelector(".ce-listen").onclick = () => { speak(c.en); sfx.play("tap"); };
    const b = coachBig("记住了", "check");
    b.onclick = () => { sfx.play("tap"); coachNext(); };
    bottom.appendChild(b);
  }
  function coachFollow(s, el, bottom) {
    const c = s.c;
    const opts = c.options || {};
    let keys = Object.keys(opts);
    // 洗牌：答案不固定在 A，跟做才像真检验
    for (let i = keys.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      const t = keys[i]; keys[i] = keys[j]; keys[j] = t;
    }
    el.innerHTML =
      '<div class="coach-kick"><span class="pill green">' + icon("pencil", 13) + (s.retry ? " 错题再答一次" : " 跟做 · 点一下就行") + "</span></div>"
      + '<div class="coach-q">' + esc(c.q) + "</div>"
      + '<div class="coach-opts" id="coachOpts">'
      + keys.map((k) => '<button class="opt coach-opt" data-k="' + esc(k) + '" type="button">'
        + '<span class="o-key">' + esc(k) + "</span><span>" + esc(opts[k]) + "</span></button>").join("")
      + "</div>"
      + '<div class="coach-fb-zone" id="coachFb"></div>';
    el.querySelectorAll(".coach-opt").forEach((b) => {
      b.onclick = () => {
        const picked = opts[b.dataset.k];
        const ok = picked === c.answer;
        coach.total++;
        if (ok) { coach.streak++; coach.correct++; coach.best = Math.max(coach.best, coach.streak); }
        else { coach.streak = 0; }
        el.querySelectorAll(".coach-opt").forEach((x) => {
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
        if (!ok) coachAiBtn(c.q, opts, picked, c.answer);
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
        };
        bottom.appendChild(nxt);
      };
    });
  }
  function coachHl(en, hl) {
    let out = esc(en);
    (hl || []).forEach((h) => {
      if (!h) return;
      const plain = esc(h);
      out = out.split(plain).join("<mark>" + plain + "</mark>");
    });
    return out;
  }
  function coachKeyWords(ans) {
    const STOP = new Set(["the","a","an","is","are","am","was","were","to","of","for","and","in","on","at","my","me","her","his","its","our","your","their","it","he","she","they","we","i","you","not","very","so","but","with","by","from","be","been","being","have","has","had","do","does","did","will","would","can","could","should","may","might","must"]);
    return String(ans || "").split(/\s+/).map((w) => {
      const clean = w.replace(/[^a-zA-Z']/g, "");
      if (!clean) return "____";
      if (STOP.has(clean.toLowerCase())) return "____";
      return clean[0].toUpperCase() + "_".repeat(Math.max(1, clean.length - 1));
    }).join(" ");
  }
  function coachProduce(s, el, bottom) {
    const c = s.c;
    el.innerHTML =
      '<div class="coach-kick"><span class="pill gold">' + icon("award", 13) + (s.retry ? " 错题再写一次" : " 回译 · 写不出的有三档台阶") + "</span></div>"
      + '<div class="coach-cn">' + esc(c.cn) + "</div>"
      + '<div class="coach-scaff" id="coachScaff">'
      + '<button class="chip" id="scaffStruct" type="button">' + icon("layers", 13) + "① 结构提示</button>"
      + '<button class="chip" id="scaffWords" type="button">' + icon("key", 13) + "② 要单词</button>"
      + "</div>"
      + '<div class="coach-scaff-out" id="scaffOut"></div>'
      + '<div class="coach-produce-row"><input class="input" id="produceInpC" placeholder="写出英文句子" autocomplete="off" spellcheck="false">'
      + '<button class="btn btn-primary" id="produceGoC" type="button">' + icon("check", 14) + "检查</button></div>"
      + '<div class="coach-fb-zone" id="coachFb"></div>';
    const structB = $("scaffStruct"), wordsB = $("scaffWords"), out = $("scaffOut"), inp = $("produceInpC"), go = $("produceGoC");
    let structShown = false, wordsShown = false;
    structB.onclick = () => {
      structShown = true;
      out.innerHTML = '<div class="coach-scaff-panel">' + icon("layers", 14) + " 结构提示：" + esc(c.hint || "主语 + 时态动词 + 其余，先搭骨架再填肉") + "</div>";
      sfx.play("tap");
    };
    wordsB.onclick = () => {
      wordsShown = true;
      let h = '<div class="coach-scaff-panel">' + icon("key", 14) + ' 关键词（首字母提示）：<span class=\"coach-kw\">' + esc(coachKeyWords(c.answer)) + "</span></div>";
      if (!structShown && c.hint) h += '<div class="coach-scaff-panel dim-p">结构提示：' + esc(c.hint) + "</div>";
      out.innerHTML = h;
      sfx.play("tap");
    };
    const check = () => {
      const v = normFill(inp.value);
      const ok = [c.answer].map(normFill).indexOf(v) >= 0;
      coach.total++;
      if (ok) { coach.streak++; coach.correct++; coach.best = Math.max(coach.best, coach.streak); }
      else { coach.streak = 0; }
      inp.disabled = true; go.disabled = true;
      if (!ok) { if (!s.review) reviewAdd(coach.d.id, "produce", c); }
      else if (s.review) { reviewRemove(coach.d.id, c.q); }
      sfx.play(ok ? "correct" : "wrong");
      if (ok && coach.streak >= 3) toast("连胜 " + coach.streak + "！", "gold", 1500);
      const fb = coachFb(ok,
        '<div class="flex" style="font-weight:800;gap:6px">' + icon(ok ? "check" : "x", 16)
        + (ok ? " 真会了！" : " 参考答案：" + esc(c.answer)) + "</div>"
        + (!ok && v ? '<div class="fb-row dim">你写的是：' + esc(v) + "</div>" : "")
        + (c.why ? '<div class="fb-row">' + esc(c.why) + "</div>" : ""));
      if (!ok) {
        const hear = document.createElement("button");
        hear.type = "button";
        hear.className = "btn btn-ghost coach-hear";
        hear.innerHTML = icon("volume", 14) + "听答案";
        hear.onclick = () => { speak(c.answer); sfx.play("tap"); };
        fb.appendChild(hear);
      }
      $("coachFb").appendChild(fb);
      if (!ok) coachAiBtn(c.cn, null, v || "(未填写)", c.answer);
      const nxt = coachBig(ok ? "下一口" : (s.retry ? "再试一次" : "下一口"), ok ? "arrowR" : "refresh");
      nxt.onclick = () => {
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
      };
      bottom.appendChild(nxt);
    };
    go.onclick = check;
    inp.addEventListener("keydown", (e) => { if (e.key === "Enter" && !inp.disabled) check(); });
    setTimeout(() => inp.focus(), 60);
  }
  function coachStars(n) {
    let h = '<div class="coach-stars">';
    for (let i = 1; i <= 3; i++) h += '<span class="star' + (i <= n ? " on" : "") + '">' + (i <= n ? "★" : "☆") + "</span>";
    return h + "</div>";
  }
  function coachWrap(s, el, bottom) {
    const c = s.c;
    const stars = coach.best >= 6 ? 3 : coach.best >= 4 ? 2 : coach.best >= 1 ? 1 : 0;
    const msg = stars === 3 ? "连对 " + coach.best + " 次！这节真拿下了"
      : stars === 2 ? "不错，连对 " + coach.best + " 次，错题已安排再打"
      : stars === 1 ? "摸到门了，错题明天还会来" : "别灰心，错题已加入复习队列";
    const pct = coach.total ? Math.round(coach.correct / coach.total * 100) : 0;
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
      + '<div class="cd-row"><span>本篇掌握度</span><b>' + pct + "%</b></div>"
      + '<div class="pbar gold"><div style="width:' + pct + '%"></div></div>'
      + misHtml
      + '<div class="cd-sec"><div class="cd-lab">' + icon("trend", 13) + " 距 146 分（当前约 " + to146 + " 分）</div>"
      + '<div class="pbar gold"><div style="width:' + Math.round((to146 - 46) / 100 * 100) + '%"></div></div></div>'
      + "</div>"
      + '<div class="tc-mastery"><span class="fs13 dim" style="font-weight:800">这节你感觉？</span>'
      + '<button class="btn btn-ghost" data-m="1">' + icon("check", 13) + "会了</button>"
      + '<button class="btn btn-ghost" data-m="0">' + icon("eye", 13) + "模糊</button>"
      + '<button class="btn btn-ghost" data-m="-1">' + icon("x", 13) + "不会</button></div></div>";
    el.querySelectorAll(".tc-mastery button").forEach((b) => {
      b.onclick = () => {
        store.set("tut_mastery_" + coach.d.id, b.dataset.m);
        const msgs = { "1": "漂亮，明天复习见！", "0": "已记下「模糊」，明天自动安排复习", "-1": "已记下「不会」，这篇会进复习优先队列" };
        toast(msgs[b.dataset.m] || "", b.dataset.m === "1" ? "ok" : b.dataset.m === "-1" ? "err" : "gold");
        el.querySelectorAll(".tc-mastery button").forEach((x) => x.classList.remove("active"));
        b.classList.add("active");
        sfx.play("tap");
      };
    });
    const b = coachBig("完成并打卡", "award", "coach-cta");
    b.onclick = () => {
      store.set("tut_done_" + coach.d.id, "1");
      sfx.play("complete");
      closeCoach(true);
    };
    bottom.appendChild(b);
  }
'''

io.open(r"scripts\_coach_block.js", "w", encoding="utf-8", newline="\n").write(js)
print("written", len(js))


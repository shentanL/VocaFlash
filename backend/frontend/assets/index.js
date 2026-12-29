/* 首页 v3 — Premium Learning Workstation（信息层级：今日学习 > 状态 > 能力/历史） */
(function () {
  const app = $("app");
  app.innerHTML = skeletonCards(4, 110);
  const h = new Date().getHours();
  const greet = h < 5 ? "夜深了，少量学习刚刚好" : h < 12 ? "早上好" : h < 14 ? "中午好" : h < 18 ? "下午好" : "晚上好";
  const DECK_NAMES = {};

  function fetchAll() {
    return Promise.all([
      apiGet("/api/stats/overview").catch(() => null),
      apiGet("/api/stats/due").catch(() => null),
      apiGet("/api/exam-countdown").catch(() => null),
      apiGet("/api/path/stages").catch(() => null),
      apiGet("/api/path/status").catch(() => null),
      apiGet("/api/stats/level").catch(() => null),
      apiGet("/api/stats/history").catch(() => null),
      apiGet("/api/today/plan").catch(() => null),
      apiGet("/api/weekly/status").catch(() => null),
    ]);
  }

  fetchAll().then((rs) => renderAll(rs[0], rs[1], rs[2], rs[3], rs[4], rs[5], rs[6], rs[7], rs[8]));

  function deckKey(due) {
    let k = store.get("deck", "zhuanshengben");
    const decks = due ? due.decks.filter((d) => d.key !== "cartoon") : [];
    if (decks.length && !decks.some((d) => d.key === k)) k = decks[0].key;
    const mg = due && due.merged_round2 && due.merged_round2.active ? due.merged_round2 : null;
    if (mg && (mg.decks || []).includes(k)) k = "zhuanshengben";
    return k;
  }

  function renderAll(ov, due, cd, stages, pstat, lv, hist, plan, weekly) {
    if (!ov) { app.innerHTML = emptyState("alert", "后端未连接", "请先启动 VocaFlash 后端（start.bat）"); return; }
    const dk = due ? deckKey(due) : "zhuanshengben";
    const ddeck = due ? due.decks.find((d) => d.key === dk) : null;
    const merged = due && due.merged_round2 && due.merged_round2.active ? due.merged_round2 : null;
    const mergedActive = !!(merged && (merged.decks || []).includes(dk));
    let chips = "";
    if (due) {
      let mergedChipDone = false;
      due.decks.filter((d) => d.key !== "cartoon").forEach((d) => {
        DECK_NAMES[d.key] = d.name;
        if (merged && (merged.decks || []).includes(d.key)) {
          if (mergedChipDone) return;
          mergedChipDone = true;
          chips += '<button class="chip' + (mergedActive ? " active" : "") + '" data-deck="zhuanshengben">中考 + 专升本核心</button>';
          return;
        }
        chips += '<button class="chip' + (d.key === dk ? " active" : "") + '" data-deck="' + d.key + '">' + esc(d.name) + '</button>';
      });
    }
    const dueN = ddeck ? ddeck.due : 0, newN = ddeck ? ddeck.new : 0;
    const pathState = (window.Path && Path.get()) || {};
    const diagDone = !!pathState.diagnostic_done;
    const stagesList = (stages && stages.stages) || [];
    const curStage = diagDone && stagesList.length && window.Path ? Path.stageById(stagesList, pathState.stage_id) : null;
    const capNew = ddeck ? (ddeck.new_daily || 5) : (lv ? lv.new_daily : 5);
    const capRev = ddeck ? (ddeck.review_daily || 12) : (lv ? lv.review_daily : 12);
    const totalTarget = (dk === "zhuanshengben") ? 50 : (capNew + capRev);
    const newDoneToday = (ov && ov.today && ov.today.new_count) || 0;
    const newQuotaLeft = Math.max(0, capNew - newDoneToday);
    const newWordN = Math.min(newN, newQuotaLeft);
    const revN = Math.max(0, totalTarget - newWordN);
    const hasWords = revN > 0 || newWordN > 0;
    const wordMin = Math.max(1, Math.round((revN + newWordN) * 0.35));
    const today = new Date().toLocaleDateString("zh-CN", { month: "long", day: "numeric", weekday: "long" });
    const locked = !!(weekly && weekly.locked);

    app.innerHTML =
      '<div class="hv-page">'
      + '<header class="hv-head">'
      + '<div><div class="hv-date">' + today + ' · ' + esc(mergedActive ? "中考 + 专升本核心" : (DECK_NAMES[dk] || "")) + '</div><h1 class="hv-greet">' + greet + '</h1></div>'
      + '<div class="hv-head-right">'
      + (weekly ? '<a class="hv-pill' + (locked ? " warn" : "") + '" href="/weekly">' + icon("calendar", 13)
        + (locked ? "周测逾期 · 去完成" : (weekly.available && weekly.available.eligible_count ? "本周周测 · " + weekly.available.eligible_count + " 词" : "每周测评")) + '</a>' : '')
      + '</div></header>'
      + '<div id="resumeZone"></div>'
      + (merged ? '<div class="hv-lock" style="margin-bottom:12px;background:rgba(79,140,255,.06);border-color:rgba(79,140,255,.22);color:#b8cbe8"><span>' + icon("layers", 14) + ' 二轮合并：中考池 + 专升本核心池已合并，点「开始学习」一轮一起复习</span></div>' : '')
      + (locked ? '<div class="hv-lock"><span>' + icon("alert", 14) + ' 上周每周测评逾期未完成，正常学习已锁定。完成测评后立即解锁（分数不影响解锁）。</span><a class="btn btn-ghost btn-sm" href="/weekly">去完成周测</a></div>' : '')
      + '<div class="hv-hero">'
      + renderHero(hasWords, totalTarget, revN, newWordN, wordMin, dk, chips, lv, plan, locked, ov)
      + renderSide(cd, lv, ov)
      + '</div>'
      + renderStrip(ov, ddeck, cd, plan)
      + '<div class="hv-row2">'
      + renderPathPanel(diagDone, curStage, stagesList, pathState, pstat)
      + renderLinks()
      + '</div>'
      + '<section class="hv-panel home-reveal" id="hvAbilitySummary" style="margin-bottom:14px">'
      + '<div class="hv-panel-head"><div class="hv-panel-title">' + icon("sparkles", 15) + ' 能力概览</div>'
      + '<a class="hv-pill" href="/ability">完整能力分析 ' + icon("chevR", 12) + '</a></div>'
      + '<div class="fs12 dim">正在加载能力摘要…</div></section>'
      + renderHistory(hist)
      + '</div>';
    bindDeckChips(due);
    renderResume();
    loadAbilitySummary();
    if (window.VocaMoments) {
      const heroEl = app.querySelector(".hv-hero-main");
      if (heroEl) VocaMoments.spotlight(heroEl);
      const loadNum = app.querySelector(".hv-load b");
      if (loadNum) VocaMoments.odometer(loadNum, hasWords ? totalTarget : 0);
    }
    requestAnimationFrame(() => {
      document.querySelectorAll(".home-reveal").forEach((el, i) => { el.style.animationDelay = (0.04 * i) + "s"; el.classList.add("in"); });
    });
  }

  function renderHero(hasWords, total, revN, newWordN, wordMin, dk, chips, lv, plan, locked, ov) {
    const primaryHref = locked ? "/weekly" : ("/study?deck=" + encodeURIComponent(dk));
    const primaryText = locked ? "去完成每周测评" : (hasWords ? "开始学习" : "浏览词库");
    const label = hasWords ? ("张卡 · 约 " + wordMin + " 分钟 · 复习 " + revN + " + 新词 " + newWordN) : "今日任务已清完";
    return '<section class="hv-hero-main home-reveal">'
      + '<div class="hv-kicker">Today’s focus</div>'
      + '<div class="hv-load"><b>' + (hasWords ? total : 0) + '</b><span>' + label + '</span></div>'
      + '<div class="hv-load-sub">' + (locked ? "周测优先，完成后即可恢复学习。" : (hasWords ? "先复习到期词，再按基础 → 核心 → 提高补新词。" : "可以休息，或去练习/错题本巩固。")) + '</div>'
      + '<div class="hv-split">'
      + '<div><b>' + revN + '</b><span>本轮复习</span></div>'
      + '<div><b>' + newWordN + '</b><span>本轮新词</span></div>'
      + '<div><b>~' + wordMin + '</b><span>预计分钟</span></div>'
      + (lv ? '<div><b class="amber">L' + lv.level + '</b><span>当前等级</span></div>' : '')
      + '</div>'
      + '<div class="hv-hero-actions">'
      + (locked
        ? '<a class="btn btn-primary hv-primary" href="/weekly">' + icon("calendar", 15) + ' 去完成每周测评</a>'
        : (hasWords ? '<a class="btn btn-primary hv-primary" id="ctaWords" href="' + primaryHref + '">' + icon("play", 15) + ' 开始学习</a>'
          : '<a class="btn btn-primary hv-primary" href="/vocab">浏览词库</a>'))
      + (hasWords && !locked ? '<a class="btn btn-ghost btn-sm" href="/vocab">查看词库</a>' : '')
      + '</div>'
      + (chips ? '<div class="hv-deck"><span class="hv-deck-label">词库</span><div class="chips" id="deckChips">' + chips + '</div></div>' : '')
      + '</section>';
  }

  function renderSide(cd, lv, ov) {
    const exams = cd ? (cd.exams || []).filter((e) => !e.passed) : [];
    const e = exams[0];
    const streak = (ov && ov.streak_days) || 0;
    return '<aside class="hv-side">'
      + '<div class="hv-side-card accent home-reveal"><div class="k">Exam countdown</div>'
      + (e ? '<div class="big">' + e.days_left + '<small>天</small></div><div class="sub">' + esc(e.name) + ' · ' + esc(e.exam_date) + '</div>'
        : '<div class="big">—<small>天</small></div><div class="sub">尚未设置考试日期</div>')
      + '</div>'
      + '<div class="hv-side-card home-reveal"><div class="k">Current level</div>'
      + (lv ? '<div class="big">L' + lv.level + '<small>' + esc(String(lv.title || "").replace("L" + lv.level, "").trim()) + '</small></div><div class="sub">已学 ' + (ov.learned_words || 0) + ' 词 · 已掌握 ' + (ov.mastered_words || 0) + ' 词</div>'
        : '<div class="big">—</div><div class="sub">继续学习提升等级</div>')
      + '</div>'
      + '</aside>';
  }

  function renderStrip(ov, dd, cd, plan) {
    const t = (ov && ov.today) || {};
    const done = (t.new_count || 0) + (t.review_count || 0);
    const mins = Math.max(1, Math.round((t.study_seconds || 0) / 60));
    const streak = (ov && ov.streak_days) || 0;
    const upcoming = dd ? (dd.upcoming || 0) : 0;
    const exams = cd ? (cd.exams || []).filter((e) => !e.passed) : [];
    return '<div class="hv-strip">'
      + '<div class="hv-stat good home-reveal"><div class="k">今日进度</div><div class="v">' + done + '<small>张</small></div><div class="s">复习 ' + (t.review_count || 0) + ' · 新词 ' + (t.new_count || 0) + ' · ' + mins + ' 分钟</div></div>'
      + '<div class="hv-stat home-reveal"><div class="k">连续学习</div><div class="v">' + streak + '<small>天</small></div><div class="s">' + (streak ? "保持节奏，稳过线" : "今天开始也算") + '</div></div>'
      + '<div class="hv-stat home-reveal"><div class="k">未来 7 天待复习</div><div class="v">' + upcoming + '<small>词</small></div><div class="s">' + (plan && plan.delayed ? "延迟验证待做 " + plan.delayed.pending + " 项" : "按计划滚动复习") + '</div></div>'
      + '<div class="hv-stat home-reveal"><div class="k">待强化</div><div class="v">' + (plan && plan.weak ? (plan.weak.total || 0) : 0) + '<small>词</small></div><div class="s">' + (plan && plan.weak && plan.weak.dims && plan.weak.dims.length ? plan.weak.dims.map((d) => esc(d.label) + " " + d.words).join(" · ") : "暂无薄弱记录") + '</div></div>'
      + '</div>';
  }

  function renderPathPanel(diagDone, curStage, stagesList, pathState, pstat) {
    if (!diagDone || !curStage) {
      const welcomed = store.get("coach_intro");
      return '<section class="hv-panel home-reveal"><div class="hv-panel-head"><div class="hv-panel-title">' + icon("target", 15) + ' 起点诊断</div></div>'
        + '<div class="hv-panel-sub">用 10 道题 · 约 3 分钟确定起点，首页只推荐当前最值得做的一件事。</div>'
        + '<div class="hv-hero-actions"><button class="btn btn-ghost" id="diagBtn">开始诊断</button>'
        + (welcomed ? '' : '<button class="btn btn-ghost" id="welcomeSkip">先逛逛</button>') + '</div></section>';
    }
    const progress = pathState.quests_in_stage || 0;
    const totalDots = (window.Path && Path.QUESTS_PER_STAGE) || 3;
    const goal = ((pstat && pstat.stages) || []).find((s) => s.id === curStage.id);
    const curN = goal ? goal.cur : 0, needN = goal ? goal.need : 1, unit = goal ? goal.unit : "";
    const pct = goal ? Math.min(100, Math.round(goal.progress * 100)) : 0;
    const goalDone = goal ? goal.done : false;
    let progressHtml = "";
    if (goal && goal.metric === "words") {
      progressHtml = '<div class="hv-path-goal"><i style="width:' + pct + '%"></i></div><div class="hv-path-num">' + curN + " / " + needN + " " + esc(unit) + " · " + pct + '%</div>';
    } else {
      let dots = "";
      for (let i = 0; i < totalDots; i++) dots += '<span class="q-dot' + (i < progress ? ' on' : '') + '"></span>';
      progressHtml = '<div class="hv-path-num" style="font-size:14px;letter-spacing:3px">' + dots + '</div><div class="hv-path-num">已打卡 ' + (pathState.total_quests || 0) + ' 次 · 本关 ' + progress + " / " + totalDots + '</div>';
    }
    return '<section class="hv-panel home-reveal"><div class="hv-panel-head"><div class="hv-panel-title">' + icon("target", 15) + ' 学习路径 · 第 ' + curStage.id + ' 关</div>'
      + '<span class="fs12 faint">' + esc(curStage.score_from || "") + '→' + esc(curStage.score_to || "") + ' 分</span></div>'
      + '<div class="fs13" style="font-weight:600;line-height:1.55">' + esc(curStage.title || "") + '</div>'
      + '<div class="hv-panel-sub" style="margin-top:4px">' + esc(curStage.quest || "") + '</div>'
      + progressHtml
      + '<div class="hv-panel-sub" style="margin-top:10px">达标 ' + pct + '% · 打卡 ' + (pathState.total_quests || 0) + ' 次'
      + (goalDone ? ' · <span style="color:var(--accent);font-weight:700">已达标</span>' : '') + '</div>'
      + '<div class="hv-hero-actions" style="margin-top:12px">'
      + '<a class="btn btn-ghost btn-sm" id="startStage" href="' + esc(curStage.deep_link || curStage.href || '/practice?tab=exam') + '">去完成本关</a>'
      + (goalDone ? '<button class="btn btn-ghost btn-sm" id="questDone">' + icon("check", 14) + ' 打卡升进度</button>' : '')
      + '</div></section>';
  }

  function renderLinks() {
    const rows = [
      ["rotate", "错题本", "/wrongs"], ["book", "语法教程", "/tutorials"],
      ["target", "练习", "/practice"], ["pencil", "写作翻译", "/essay"],
      ["layers", "词库", "/vocab"], ["calendar", "每周测评", "/weekly"],
    ];
    return '<section class="hv-panel home-reveal"><div class="hv-panel-head"><div class="hv-panel-title">' + icon("layers", 15) + ' 继续做什么</div><span class="fs12 faint">按需要进入</span></div>'
      + '<div class="hv-link-grid">'
      + rows.map((r) => '<a class="hv-link" href="' + r[2] + '">' + icon(r[0], 15) + '<span>' + r[1] + '</span>' + icon("chevR", 12).replace('class="', 'class="go ')).join("")
      + '</div></section>';
  }

  function renderHistory(h) {
    if (!h || !h.days || !h.days.length) return "";
    const map = {};
    h.days.forEach((d) => { map[d.date] = d.new_count + d.review_count; });
    const firstD = new Date(h.days[0].date + "T00:00:00");
    const lastD = new Date(h.days[h.days.length - 1].date + "T00:00:00");
    const dow0 = (firstD.getDay() + 6) % 7;
    const start = new Date(firstD); start.setDate(start.getDate() - dow0);
    const cols = Math.ceil((lastD - start) / 86400000 / 7) + 1;
    const fmt = (d) => d.toISOString().slice(0, 10);
    const lvl = (n) => (!n ? 0 : n <= 20 ? 1 : n <= 50 ? 2 : n <= 100 ? 3 : 4);
    let rows = "";
    for (let w = 0; w < 7; w++) {
      let cells = "";
      for (let c = 0; c < cols; c++) {
        const d = new Date(start); d.setDate(start.getDate() + c * 7 + w);
        const k = fmt(d), n = map[k] || 0;
        cells += '<span class="hist-cell h' + lvl(n) + '" title="' + k + ' · ' + n + ' 张卡"></span>';
      }
      rows += '<div class="hist-row">' + cells + "</div>";
    }
    const avg = h.total_days ? Math.round(h.total_cards / h.total_days) : 0;
    return '<details class="hv-history home-reveal"><summary><span>' + icon("calendar", 15) + ' 学习记录 · 累计 ' + h.total_days + ' 天 · ' + h.total_cards + ' 张卡</span><span class="fs12 faint">日均 ' + avg + ' 张</span></summary>'
      + '<div class="hv-history-body"><div class="fs12 dim" style="margin-bottom:8px">新词 ' + h.total_new + ' + 复习 ' + h.total_review + ' · ' + h.days[0].date + ' → ' + h.days[h.days.length - 1].date + '</div>'
      + '<div class="hist-scroll" tabindex="0" role="group" aria-label="学习记录热力图"><div class="hist-grid">' + rows + '</div></div>'
      + '<div class="fs11 faint" style="margin-top:8px">浅 → 深 = 每天背卡数从少到多</div></div></details>';
  }

  function loadAbilitySummary() {
    apiGet("/api/ability/summary").then((r) => {
      const box = $("hvAbilitySummary");
      if (!box) return;
      const ab = r.abilities || {}, m = r.mastery || {}, t = m.tiers || {};
      const dims = [["meaning", "词义识别"], ["recall", "主动提取"], ["spelling", "拼写"], ["context", "语境理解"]];
      const pct = (x) => x == null ? "—" : Math.round(x * 100) + "%";
      box.innerHTML = '<div class="hv-panel-head"><div class="hv-panel-title">' + icon("sparkles", 15) + ' 能力概览</div>'
        + '<a class="hv-pill" href="/ability">完整能力分析 ' + icon("chevR", 12) + '</a></div>'
        + '<div class="hv-summary-grid">' + dims.map(([k, label]) => {
          const a = ab[k] || {};
          return '<div class="hv-dim"><div class="k">' + label + '</div><div class="v">' + pct(a.accuracy)
            + '</div><div class="s">' + (a.correct || 0) + " / " + (a.attempts || 0) + ' 次</div></div>';
        }).join("") + '</div>'
        + '<div class="hv-mastery">已学 ' + (m.learned || 0) + ' 词 · 稳固 ' + (t.durable || 0) + ' · 稳定 ' + (t.stable || 0)
        + ' · 脆弱 ' + (t.fragile || 0) + ' · FSRS 期望保持率 <b>' + pct(m.expected_recall) + '</b> · 详细训练与延迟验证见能力页。</div>';
    }).catch(() => {
      const box = $("hvAbilitySummary");
      if (box) box.innerHTML = '<div class="hv-panel-head"><div class="hv-panel-title">能力概览</div><a class="hv-pill" href="/ability">完整能力分析 →</a></div><div class="fs12 faint">能力摘要暂不可用，不影响今日学习；可进入能力页查看。</div>';
    });
  }

  function bindDeckChips(due) {
    document.querySelectorAll("#deckChips .chip").forEach((c) => {
      c.onclick = () => {
        const k = c.dataset.deck;
        store.set("deck", k);
        if (due) {
          const d = due.decks.find((x) => x.key === k);
          const r1 = document.querySelector("#stepRev"), r2 = document.querySelector("#stepNew");
          const _cn = d ? (d.new_daily || 5) : 5, _cr = d ? (d.review_daily || 12) : 12;
          const _nn = Math.min(d ? d.new : 0, _cn);
          if (r2) r2.textContent = _nn;
          if (r1) r1.textContent = Math.max(0, ((k === "zhuanshengben") ? 50 : (_cn + _cr)) - _nn);
          const ws = $("ctaWords"); if (ws) ws.href = "/study?deck=" + k;
        }
        sfx.play("tap");
        location.reload();
      };
    });
    const skip = $("welcomeSkip");
    if (skip) skip.onclick = () => { store.set("coach_intro", "1"); const wc = document.querySelector(".home-welcome"); if (wc) wc.remove(); skip.remove(); sfx.play("tap"); };
  }

  function renderResume() {
    const zone = $("resumeZone"); if (!zone) return;
    const dk = store.get("deck", "zhuanshengben");
    apiGet("/api/sessions/pending?deck_key=" + encodeURIComponent(dk)).then((d) => {
      if (!d || !d.session_id) { zone.innerHTML = ""; return; }
      zone.innerHTML = '<div class="hv-lock" style="background:rgba(79,140,255,.06);border-color:rgba(79,140,255,.22);color:#b8cbe8"><span>' + icon("rotate", 14) + ' 上次还没学完 · ' + esc(d.label || "学习") + ' · 剩 ' + d.remaining + ' 张卡</span><a class="btn btn-ghost btn-sm" href="/study">继续</a></div>';
    }).catch(() => { zone.innerHTML = ""; });
  }

  document.addEventListener("click", async (ev) => {
    if (ev.target.closest("#cdAdd")) {
      const name = $("cdName").value.trim(), date = $("cdDate").value;
      if (!name || !date) { toast("请填写考试名称和日期", "err"); return; }
      try {
        await apiPost("/api/exam-countdown", { name, exam_date: date, exam_type: "zhuanshengben" });
        toast("倒计时已设置", "ok"); sfx.play("correct"); setTimeout(() => location.reload(), 500);
      } catch (e) { toast(e.message, "err"); }
    }
  });

  document.addEventListener("click", async (e) => {
    const diag = e.target.closest("#diagBtn");
    if (diag) { store.set("coach_intro", "1"); Path.runDiagnostic(() => location.reload()); return; }
    const qd = e.target.closest("#questDone");
    if (qd) {
      const sts = await Path.stages();
      const res = await Path.completeQuest(sts);
      showQuestModal(res, () => reloadHome());
    }
  });

  function showQuestModal(res, onClose) {
    const ok = res && res.ok;
    const ic = ok ? (res.type === "levelup" || res.type === "top" ? "award" : "check") : "alert";
    const cls = ok ? "ok" : "warn";
    const mask = document.createElement("div");
    mask.className = "modal-mask";
    mask.innerHTML = '<div class="modal quest-modal"><div class="qm-icon ' + cls + '">' + icon(ic, 30) + '</div>'
      + '<div class="qm-title">' + esc(res.title || "") + '</div><div class="qm-desc">' + esc(res.desc || "") + '</div>'
      + '<button class="btn btn-primary btn-block" id="qmOk">' + (ok ? "太好了" : "知道了") + "</button></div>";
    document.body.appendChild(mask);
    mask.onclick = (ev) => { if (ev.target === mask) close(); };
    mask.querySelector("#qmOk").onclick = close;
    function close() { mask.remove(); sfx.play("tap"); onClose && onClose(); }
  }

  function reloadHome() {
    app.innerHTML = skeletonCards(4, 110);
    fetchAll().then((rs) => renderAll(rs[0], rs[1], rs[2], rs[3], rs[4], rs[5], rs[6], rs[7], rs[8]));
  }
})();

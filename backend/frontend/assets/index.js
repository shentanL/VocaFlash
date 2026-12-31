/* 首页 · 卡通机械工坊工作台（Blueprint v1.0）
   信息优先级：今日学习 CTA > 今日进度/任务 > 四维能力 > 成就/待办/周测 > 学习记录 */
(function () {
  const app = $("app");
  document.body.classList.add("ws-home-page");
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
      apiGet("/api/ability/summary").catch(() => null),
    ]);
  }

  fetchAll().then((rs) => renderAll(rs[0], rs[1], rs[2], rs[3], rs[4], rs[5], rs[6], rs[7], rs[8], rs[9]));

  function deckKey(due) {
    let k = store.get("deck", "zhuanshengben");
    const decks = due ? due.decks.filter((d) => d.key !== "cartoon") : [];
    if (decks.length && !decks.some((d) => d.key === k)) k = decks[0].key;
    const mg = due && due.merged_round2 && due.merged_round2.active ? due.merged_round2 : null;
    if (mg && (mg.decks || []).includes(k)) k = "zhuanshengben";
    return k;
  }

  function escAttr(s) { return esc(String(s == null ? "" : s)); }

  function renderAll(ov, due, cd, stages, pstat, lv, hist, plan, weekly, ability) {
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
          chips += '<button class="ws-chip' + (mergedActive ? " active" : "") + '" data-deck="zhuanshengben">中考 + 专升本核心</button>';
          return;
        }
        chips += '<button class="ws-chip' + (d.key === dk ? " active" : "") + '" data-deck="' + escAttr(d.key) + '">' + esc(d.name) + "</button>";
      });
    }
    const dueN = ddeck ? ddeck.due : 0, newN = ddeck ? ddeck.new : 0;
    const scopeDecks = mergedActive
      ? (merged.decks || []).map((k) => due.decks.find((x) => x.key === k)).filter(Boolean)
      : (ddeck ? [ddeck] : []);
    const scope = {
      due: scopeDecks.reduce((s, x) => s + (x.due || 0), 0),
      new: scopeDecks.reduce((s, x) => s + (x.new || 0), 0),
      upcoming: scopeDecks.reduce((s, x) => s + (x.upcoming || 0), 0),
    };
    const pathState = (window.Path && Path.get()) || {};
    const diagDone = !!pathState.diagnostic_done;
    const stagesList = (stages && stages.stages) || [];
    const curStage = diagDone && stagesList.length && window.Path ? Path.stageById(stagesList, pathState.stage_id) : null;
    const capNew = ddeck ? (ddeck.new_daily || 5) : (lv ? lv.new_daily : 5);
    const capRev = ddeck ? (ddeck.review_daily || 12) : (lv ? lv.review_daily : 12);
    const mergedPreview = mergedActive && merged.preview ? merged.preview : null;
    let totalTarget, newWordN, revN;
    if (mergedPreview && typeof mergedPreview.card_count === "number") {
      totalTarget = Math.max(0, mergedPreview.card_count);
      newWordN = Math.max(0, mergedPreview.new_count || 0);
      revN = Math.max(0, totalTarget - newWordN);
    } else {
      totalTarget = (dk === "zhuanshengben") ? 50 : (capNew + capRev);
      const newDoneToday = (ov.today && ov.today.new_count) || 0;
      const newQuotaLeft = Math.max(0, capNew - newDoneToday);
      newWordN = Math.min(newN, newQuotaLeft);
      revN = Math.max(0, totalTarget - newWordN);
    }
    const hasWords = revN > 0 || newWordN > 0;
    const wordMin = Math.max(1, Math.round((revN + newWordN) * 0.35));
    const today = new Date().toLocaleDateString("zh-CN", { month: "long", day: "numeric", weekday: "long" });
    const locked = !!(weekly && weekly.locked);
    const streak = ov.streak_days || 0;
    const learned = ov.learned_words || 0;

    /* ---- real today data ---- */
    const todayNew = (ov.today && ov.today.new_count) || 0;
    const todayReview = (ov.today && ov.today.review_count) || 0;
    const doneToday = todayNew + todayReview;
    const goalNew = (plan && plan.new && typeof plan.new.target === "number") ? plan.new.target : newWordN;
    const goalRev = (plan && plan.review && typeof plan.review.target === "number") ? plan.review.target : revN;
    const goalTotal = Math.max(1, goalNew + goalRev);
    const pct = Math.min(100, Math.round(doneToday / goalTotal * 100));
    const weakTotal = plan && plan.weak ? (plan.weak.total || 0) : 0;
    const dueLeft = plan && plan.review && typeof plan.review.due === "number" ? plan.review.due : (scope.due || 0);
    const exam = cd && (cd.exams || []).filter((e) => !e.passed)[0];

    /* ---- tasks ---- */
    const taskRow = (cls, ic, name, sub, num, done) =>
      '<div class="ws-task' + (done ? " done" : "") + '"><span class="ws-task-ico ' + cls + '">' + icon(ic, 18) + '</span>'
      + '<div><div class="ws-task-name">' + esc(name) + '</div><div class="ws-task-sub">' + esc(sub) + '</div></div>'
      + '<div class="ws-task-num">' + num + "</div></div>";
    const newRight = todayNew + ' <small>/ ' + goalNew + '</small>';
    const revRight = todayReview + ' <small>/ ' + goalRev + '</small>';
    const weakRight = weakTotal ? (weakTotal + ' <small>词待强化</small>') : '<small>已达标</small>';

    /* ---- abilities ---- */
    const abDefs = [
      ["meaning", "词义识别", "book", "blue", "#66a9e5", "#2f6f9f"],
      ["recall", "主动回忆", "bulb", "teal", "#36b99f", "#1d7d70"],
      ["spelling", "拼写输出", "pencil", "purple", "#a77ad7", "#6a45a0"],
      ["context", "语境运用", "target", "red", "#e56c5f", "#b04a38"],
    ];
    const abilitiesHtml = abDefs.map(([k, label, ic, cls, col, ink]) => {
      const a = ability && ability.abilities ? ability.abilities[k] : null;
      const attempts = a && typeof a.attempts === "number" ? a.attempts : 0;
      const enough = !!a && attempts >= 20;
      const val = enough ? Math.round((a.accuracy || 0) * 100) : null;
      const valHtml = enough
        ? val + '<small>% · 样本 ' + attempts + '</small>'
        : '<span class="ws-ability-val na">数据积累中<small>样本 ' + attempts + ' 次</small></span>';
      return '<a class="ws-card ws-ability" href="/practice" title="' + escAttr(label) + ' · 去专项训练">'
        + '<div><div class="ws-ability-head"><span class="ws-ability-ico ' + cls + '">' + icon(ic, 21) + '</span>'
        + '<span class="ws-ability-name">' + esc(label) + '</span></div>'
        + '<div class="ws-ability-val">' + valHtml + '</div></div>'
        + '<div class="ws-ability-bar" aria-hidden="true"><i style="width:' + (enough ? val : 0) + '%;background:' + col + '"></i></div></a>';
    }).join("");

    /* ---- achievements (only real records) ---- */
    const prevWeekDone = !!(weekly && weekly.previous_week && weekly.previous_week.completed);
    const achDefs = [
      { ic: "flame", cls: "", name: "连续学习", on: streak >= 7, state: streak ? streak + " 天" : "尚未开始" },
      { ic: "award", cls: "purple", name: "周测达人", on: prevWeekDone, state: prevWeekDone ? "已完成" : "待完成" },
      { ic: "library", cls: "blue", name: "词海探索者", on: learned >= 1000, state: learned >= 1000 ? learned + " 词" : learned + " / 1000 词" },
    ];
    const achHtml = achDefs.map((a) =>
      '<div class="ws-ach"><span class="ws-ach-medal ' + (a.on ? a.cls : "locked") + '">' + icon(a.on ? a.ic : "lock", 24) + '</span>'
      + '<span class="ws-ach-name">' + esc(a.name) + '</span>'
      + '<span class="ws-ach-state' + (a.on ? " on" : "") + '">' + esc(a.state) + '</span></div>').join("");

    /* ---- path row (kept from v3) ---- */
    let pathRowHtml = "";
    if (!diagDone) {
      pathRowHtml = '<div class="ws-todo-row ws-path-row"><span class="ws-todo-ico">' + icon("compass", 15) + '</span>'
        + '<div class="ws-todo-txt">起点诊断<small>10 题定级 · 生成学习路径</small></div>'
        + '<button class="ws-mini-btn" id="diagBtn">开始诊断</button></div>';
    } else if (curStage) {
      const progress = pathState.quests_in_stage || 0;
      const totalDots = (window.Path && Path.QUESTS_PER_STAGE) || 3;
      const goal = ((pstat && pstat.stages) || []).find((s) => s.id === curStage.id);
      const goalDone = goal ? goal.done : false;
      pathRowHtml = '<div class="ws-todo-row ws-path-row"><span class="ws-todo-ico">' + icon("target", 15) + '</span>'
        + '<div class="ws-todo-txt">学习路径 · 第 ' + esc(String(curStage.id)) + ' 关<small>' + esc(curStage.title || "") + ' · ' + progress + ' / ' + totalDots + '</small></div>'
        + '<span class="ws-todo-actions"><a class="ws-mini-btn ghost" id="startStage" href="' + escAttr(curStage.deep_link || curStage.href || '/practice?tab=exam') + '">去完成</a>'
        + (goalDone ? '<button class="ws-mini-btn" id="questDone">' + icon("check", 13) + ' 打卡</button>' : '')
        + '</span></div>';
    }

    /* ---- weekly arena ---- */
    const eligible = (weekly && (weekly.current_week_eligible || 0)) || 0;
    let arenaSub = "每周日进行 · 英译汉 / 汉译英各半";
    let arenaStatus = "";
    let arenaBtn = '<a class="ws-arena-cta" href="/weekly">查看周测 ' + icon("chevR", 15) + '</a>';
    if (locked) {
      arenaStatus = "周测逾期 · 完成后解锁标准学习";
      arenaBtn = '<a class="ws-arena-cta" href="/weekly">去完成周测 ' + icon("chevR", 15) + '</a>';
    } else if (weekly && weekly.sunday) {
      arenaStatus = "本周日周测进行中 · 可考 " + eligible + " 词";
      arenaBtn = '<a class="ws-arena-cta" href="/weekly">立即参加 ' + icon("chevR", 15) + '</a>';
    } else if (weekly && weekly.next_available) {
      const now = new Date(); now.setHours(0, 0, 0, 0);
      const next = new Date(weekly.next_available + "T00:00:00");
      const days = Math.max(0, Math.ceil((next - now) / 86400000));
      arenaStatus = "下次开放：" + weekly.next_available + (days > 0 ? " · 还有 " + days + " 天" : "");
      arenaBtn = '<a class="ws-arena-cta" href="/weekly">查看周测 ' + icon("chevR", 15) + '</a>';
    } else if (weekly && weekly.previous_week && weekly.previous_week.completed) {
      arenaStatus = "上周周测已完成 · 本周日开启新一期";
    }
    const weeklyButton = (weekly && (weekly.sunday || locked))
      ? '<a class="ws-mini-btn" href="/weekly">' + (locked ? "去完成" : "去参加") + '</a>'
      : '<button class="ws-mini-btn" disabled type="button" title="周日开放">未开启</button>';

    const primaryHref = locked ? "/weekly" : ("/study?deck=" + encodeURIComponent(dk));
    const primaryText = locked ? "去完成每周测评" : (hasWords ? "开始学习" : "浏览词库");
    const ctaHref = locked ? "/weekly" : (hasWords ? primaryHref : "/vocab");
    const ctaId = (!locked && hasWords) ? ' id="ctaWords"' : "";

    app.innerHTML =
      '<div class="ws-home">'
      + '<div class="ws-dash">'
      /* welcome */
      + '<section class="ws-welcome" aria-labelledby="wsGreet">'
      + '<div class="ws-welcome-date">' + esc(today) + ' · ' + esc(mergedActive ? "中考 + 专升本核心" : (DECK_NAMES[dk] || "VocaFlash")) + '</div>'
      + '<h1 id="wsGreet">' + esc(greet) + '！</h1>'
      + '<div class="ws-welcome-sub">' + (locked ? "周测逾期，完成后解锁学习" : (exam ? esc(exam.name) + " · 还有 " + exam.days_left + " 天" : "今天也要加油学习哦！")) + '</div>'
      + '</section>'
      /* progress */
      + '<section class="ws-card ws-progress" aria-label="今日学习进度">'
      + '<div class="ws-progress-top"><div><div class="ws-progress-pct" id="wsPct">' + pct + '<small>%</small></div></div>'
      + '<div class="ws-progress-goal">目标：100%<b>今日学习进度</b></div></div>'
      + '<div><div class="ws-meter" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow="' + pct + '" aria-label="今日学习进度"><i style="width:' + pct + '%"></i></div>'
      + '<div class="ws-progress-meta"><span>已学 <b>' + doneToday + '</b> / ' + goalTotal + ' 张</span><span>待学 <b>' + totalTarget + '</b> 张 · 约 ' + wordMin + ' 分钟</span></div></div>'
      + (chips ? '<div class="ws-deck-chips" id="deckChips" role="group" aria-label="选择词库">' + chips + '</div>' : '')
      + '</section>'
      /* mascot + CTA */
      + '<section class="ws-mascot" aria-label="开始今日学习">'
      + '<div class="ws-mascot-art"><img src="/static/assets/workshop/mascot-main.svg" alt="VocaFlash 机械猫驾驶员和它的学习工程车" width="1000" height="860"></div>'
      + '<a class="ws-cta"' + ctaId + ' href="' + escAttr(ctaHref) + '">' + icon("play", 28) + '<span>' + esc(primaryText) + '</span>'
      + '<span class="ws-cta-chev">' + icon("chevR", 24) + '</span></a>'
      + '</section>'
      /* tasks */
      + '<section class="ws-card ws-tasks" aria-label="今日任务"><div class="ws-card-head"><div class="ws-card-title">' + icon("clipboard", 17) + ' 今日任务</div></div>'
      + '<div class="ws-task-list">'
      + taskRow("blue", "book", "新词学习", "今日新词目标", newRight, todayNew >= goalNew && goalNew > 0)
      + taskRow("teal", "rotate", "复习单词", "到期复习目标", revRight, todayReview >= goalRev && goalRev > 0)
      + taskRow("orange", "target", "专项训练", weakTotal ? "薄弱专项待强化" : "当前无薄弱专项", weakRight, weakTotal === 0)
      + '</div></section>'
      /* abilities */
      + '<section class="ws-abilities" id="wsAbility" aria-label="四维能力">' + abilitiesHtml + '</section>'
      /* achievements */
      + '<section class="ws-card ws-achieve" aria-label="成就殿堂"><div class="ws-card-head"><div class="ws-card-title">' + icon("trophy", 17) + ' 成就殿堂</div>'
      + '<a class="ws-card-more" href="/history">更多 ' + icon("chevR", 12) + '</a></div>'
      + '<div class="ws-ach-row">' + achHtml + '</div></section>'
      /* todo */
      + '<section class="ws-card ws-todo" aria-label="待办事项"><div class="ws-card-head"><div class="ws-card-title">' + icon("alert", 17) + ' 待办事项</div>'
      + '<a class="ws-card-more" href="/practice">更多 ' + icon("chevR", 12) + '</a></div>'
      + '<div id="resumeZone"></div>'
      + '<div class="ws-todo-list">'
      + '<div class="ws-todo-row"><span class="ws-todo-ico">' + icon("rotate", 15) + '</span><div class="ws-todo-txt">复习：' + dueLeft + ' 个待复习单词<small>今日已复习 ' + todayReview + ' / ' + goalRev + '</small></div>'
      + '<a class="ws-mini-btn" href="/study?deck=' + encodeURIComponent(dk) + '">去复习</a></div>'
      + '<div class="ws-todo-row"><span class="ws-todo-ico">' + icon("target", 15) + '</span><div class="ws-todo-txt">' + (weakTotal ? "完成：专项训练 · 薄弱专项" : "专项训练 · 保持手感") + '<small>' + (weakTotal ? weakTotal + " 词待强化" : "薄弱专项已达标") + '</small></div>'
      + '<a class="ws-mini-btn" href="/practice">去训练</a></div>'
      + '<div class="ws-todo-row"><span class="ws-todo-ico">' + icon("calendar", 15) + '</span><div class="ws-todo-txt">每周竞技场<small>周日进行 · 可考 ' + eligible + ' 词</small></div>' + weeklyButton + '</div>'
      + pathRowHtml
      + '</div></section>'
      /* arena */
      + '<section class="ws-arena" aria-label="每周竞技场"><div class="ws-arena-content">'
      + '<div class="ws-arena-title">' + icon("trophy", 25) + ' 每周竞技场</div>'
      + '<div class="ws-arena-sub">' + esc(arenaSub) + '</div>'
      + (arenaStatus ? '<div class="ws-arena-status">' + icon("clock", 13) + ' ' + esc(arenaStatus) + '</div>' : '')
      + '</div>' + arenaBtn + '</section>'
      /* history */
      + renderHistory(hist)
      + '</div></div>';

    bindDeckChips(due);
    renderResume();
    if (window.VocaWorkshop) { VocaWorkshop.ensureScene(); VocaWorkshop.fillLevel(); }
    if (location.hash === "#wsAbility") {
      setTimeout(() => { const el = document.getElementById("wsAbility"); if (el) el.scrollIntoView({ block: "start" }); }, 120);
    }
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
    return '<details class="ws-history"><summary><span>' + icon("calendar", 15) + ' 学习记录 · 累计 ' + h.total_days + ' 天 · ' + h.total_cards + ' 张卡</span><span class="fs12 faint">日均 ' + avg + ' 张</span></summary>'
      + '<div class="ws-history-body"><div class="fs12 dim" style="margin-bottom:8px">新词 ' + h.total_new + ' + 复习 ' + h.total_review + ' · ' + h.days[0].date + ' → ' + h.days[h.days.length - 1].date + '</div>'
      + '<div class="hist-scroll" tabindex="0" role="group" aria-label="学习记录热力图"><div class="hist-grid">' + rows + '</div></div>'
      + '</div></details>';
  }

  function bindDeckChips(due) {
    document.querySelectorAll("#deckChips .ws-chip").forEach((c) => {
      c.onclick = () => {
        const k = c.dataset.deck;
        store.set("deck", k);
        sfx.play("tap");
        location.reload();
      };
    });
    const skip = $("welcomeSkip");
    if (skip) skip.onclick = () => { store.set("coach_intro", "1"); skip.remove(); sfx.play("tap"); };
  }

  function renderResume() {
    const zone = $("resumeZone"); if (!zone) return;
    const dk = store.get("deck", "zhuanshengben");
    apiGet("/api/sessions/pending?deck_key=" + encodeURIComponent(dk)).then((d) => {
      if (!d || !d.session_id) { zone.innerHTML = ""; return; }
      zone.innerHTML = '<div class="hv-lock"><span>' + icon("rotate", 14) + ' 上次未完成 · ' + esc(d.label || "学习") + ' · 剩 ' + d.remaining + ' 张</span><a class="btn btn-ghost btn-sm" href="/study">继续</a></div>';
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
    fetchAll().then((rs) => renderAll(rs[0], rs[1], rs[2], rs[3], rs[4], rs[5], rs[6], rs[7], rs[8], rs[9]));
  }
})();

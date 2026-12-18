/* 首页 — 深蓝夜空 × 金色航标：视觉大洗牌版 */
(function () {
  const app = $("app");
  app.innerHTML = skeletonCards(4, 110);
  const h = new Date().getHours();
  const greet = h < 5 ? "夜深了，少量学习刚刚好" : h < 12 ? "早上好" : h < 14 ? "中午好" : h < 18 ? "下午好" : "晚上好";
  const DECK_NAMES = {};

  Promise.all([
    apiGet("/api/stats/overview").catch(() => null),
    apiGet("/api/stats/due").catch(() => null),
    apiGet("/api/exam-countdown").catch(() => null),
    apiGet("/api/path/stages").catch(() => null),
    apiGet("/api/path/status").catch(() => null),
    apiGet("/api/stats/level").catch(() => null),
    apiGet("/api/stats/history").catch(() => null),
    apiGet("/api/today/plan").catch(() => null),
  ]).then((rs) => {
    const ov = rs[0], due = rs[1], cd = rs[2], stages = rs[3], pstat = rs[4];
    renderAll(ov, due, cd, stages, pstat, rs[5], rs[6], rs[7]);
  });

  function deckKey(due) {
    let k = store.get("deck", "zhuanshengben");
    const decks = due ? due.decks.filter((d) => d.key !== "cartoon") : [];
    if (decks.length && !decks.some((d) => d.key === k)) k = decks[0].key;
    return k;
  }

  function renderAll(ov, due, cd, stages, pstat, lv, hist, plan) {
    if (!ov) { app.innerHTML = emptyState("alert", "后端未连接", "请先启动 VocaFlash 后端（start.bat）"); return; }
    const dk = due ? deckKey(due) : "zhuanshengben";
    const ddeck = due ? due.decks.find((d) => d.key === dk) : null;
    let chips = "";
    if (due) due.decks.filter((d) => d.key !== "cartoon").forEach((d) => {
      DECK_NAMES[d.key] = d.name;
      chips += '<button class="chip' + (d.key === dk ? " active" : "") + '" data-deck="' + d.key + '">'
        + esc(d.name) + '</button>';
    });

    const dueN = ddeck ? ddeck.due : 0, newN = ddeck ? ddeck.new : 0;
    const pathState = Path.get();
    const diagDone = pathState.diagnostic_done;
    const stagesList = (stages && stages.stages) || [];
    const curStage = diagDone && stagesList.length ? Path.stageById(stagesList, pathState.stage_id) : null;

    // 数量跟随各词库配额（专升本 30/70 = 每轮 100；其它按等级递进；后端 stats/due 已带）
    const capNew = ddeck ? (ddeck.new_daily || 5) : (lv ? lv.new_daily : 5);
    const capRev = ddeck ? (ddeck.review_daily || 12) : (lv ? lv.review_daily : 12);
    // 每轮固定目标 = 新词配额 + 复习配额；专升本一轮 50 张（新词不足由复习补足）
    const totalTarget = (dk === "zhuanshengben") ? 50 : (capNew + capRev);
    // 今日新词额度按「天」累计：今天已学的新词要从配额里扣掉，不能每轮重置成 30
    const newDoneToday = (ov && ov.today && ov.today.new_count) || 0;
    const newQuotaLeft = Math.max(0, capNew - newDoneToday);
    const newWordN = Math.min(newN, newQuotaLeft);
    const revN = Math.max(0, totalTarget - newWordN);
    const hasWords = revN > 0 || newWordN > 0;
    const wordMin = Math.max(1, Math.round((revN + newWordN) * 0.35));
    const today = new Date().toLocaleDateString("zh-CN", { month: "long", day: "numeric", weekday: "long" });

    app.innerHTML =
      '<div class="home-stage ws">'

      + '<header class="ws-head">'
      + '<div class="ws-greet">' + greet + '</div>'
      + '<div class="ws-meta">' + today + ' · ' + esc(DECK_NAMES[dk] || '') + '</div>'
      + '</header>'

      + '<div id="resumeZone"></div>'

      + '<div class="ws-grid">'
      + '<div class="ws-main">'
      + renderWordCard(hasWords, revN, newWordN, wordMin, dk, chips, diagDone, lv, plan)
      + renderMainCard(diagDone, curStage, stagesList, pathState, pstat)
      + wordStatsLine(ddeck, ov, revN, newWordN)
      + '</div>'
      + '<aside class="ws-side">'
      + renderCdBanner(cd)
      + renderQuickLinks()
      + historyCard(hist)
      + '</aside>'
      + '</div>'

      + '<div id="volZone"></div>'
      + '</div>';
    renderVol();
    renderResume();

  /* 继续上次：与背单词页同一套后端 pending 机制（不再读 localStorage 存档） */
  function renderResume() {
    const zone = $("resumeZone"); if (!zone) return;
    const dk = store.get("deck", "zhuanshengben");
    apiGet("/api/sessions/pending?deck_key=" + encodeURIComponent(dk)).then((d) => {
      if (!d || !d.session_id) { zone.innerHTML = ""; return; }
      zone.innerHTML = '<div class="resume-bar card mb14"><span class="q-ic tone-gold">' + icon("rotate", 17) + '</span>'
        + '<span class="grow rb-t">上次还没学完 · ' + esc(d.label || "学习") + ' · 剩 ' + d.remaining + ' 张卡，接着来（进度不丢）</span>'
        + '<a class="btn btn-blue" href="/study">' + icon("play", 14) + '继续</a></div>';
    }).catch(() => { zone.innerHTML = ""; });
  }

  /* P2-5 复习量成长仪表盘: 今日 N 词/M 分钟 + 近 7 天量条(量变可视化) */
  function renderVol() {
    apiGet("/api/stats/daily?days=7").then((d) => {
      const zone = $("volZone");
      const days = (d && d.days) || [];
      if (!zone || !days.length) { if (zone) zone.innerHTML = ""; return; }
      const total = days.reduce((s, x) => s + (x.review_count || 0) + (x.new_count || 0), 0);
      const mx = Math.max(1, ...days.map((x) => (x.review_count || 0) + (x.new_count || 0)));
      const today = days[0];
      const tMin = Math.max(1, Math.round((today.study_seconds || 0) / 60));
      const tRev = (today.review_count || 0) + (today.new_count || 0);
      let bars = "";
      days.slice().reverse().forEach((x) => {
        const v = (x.review_count || 0) + (x.new_count || 0);
        const h = Math.max(3, Math.round((v / mx) * 46));
        bars += '<div class="vol-bar" title="' + x.date + " · 共 " + v + " 词\"><i style=\"height:" + h + "px\"></i></div>";
      });
      zone.innerHTML = '<section class="home-panel home-reveal"><div class="panel-inner">'
        + '<div class="flex-between flex-wrap vol-head">'
        + '<div><div class="supply-title">' + icon("trending", 15) + "复习量成长"
          + '<span class="fs12 faint" style="font-weight:600"> · 近 7 天共 ' + total + " 词</span></div>"
          + (tRev > 0
            ? '<div class="fs13 dim mt4">今日已过 <b class="num" style="color:var(--ok)">' + tRev + "</b> 词 · 复习 "
              + (today.review_count || 0) + " · 新学 " + (today.new_count || 0) + " · 用时 " + tMin + " 分钟"
              + (tRev >= 80 ? ' <span class="pill green">量起来了</span>' : "") + "</div>"
            : '<div class="fs13 dim mt4">今天还没复习——点上面开始，哪怕 2 分钟也算开张。</div>')
        + "</div>"
        + '<div class="vol-bars">' + bars + "</div>"
        + "</div></div></section>";
    }).catch(() => {});
  }
    document.querySelectorAll('#deckChips .chip').forEach((c) => {
      c.onclick = () => {
        document.querySelectorAll('#deckChips .chip').forEach((x) => x.classList.remove('active'));
        c.classList.add('active');
        const k = c.dataset.deck;
        store.set('deck', k);
        const d = due.decks.find((x) => x.key === k);
        const r1 = document.querySelector('#stepRev');
        const r2 = document.querySelector('#stepNew');
        const _cn = d ? (d.new_daily || 5) : 5, _cr = d ? (d.review_daily || 12) : 12;
        const _nn = Math.min(d ? d.new : 0, _cn);
        if (r2) r2.textContent = _nn;
        // 与主卡同公式：本轮复习 = 每轮目标 - 新词（专升本 50，其它 配额和）
        const _tt = (k === "zhuanshengben") ? 50 : (_cn + _cr);
        if (r1) r1.textContent = Math.max(0, _tt - _nn);
        const ws = $('ctaWords'); if (ws) ws.href = '/study?deck=' + k;
        sfx.play('tap');
      };
    });
    const ws = $('welcomeSkip');
    if (ws) ws.onclick = () => { store.set('coach_intro', '1'); const wc = document.querySelector('.home-welcome'); if (wc) wc.remove(); ws.remove(); sfx.play('tap'); };
    requestAnimationFrame(() => {
      document.querySelectorAll('.home-reveal').forEach((el, i) => {
        el.style.animationDelay = (0.07 * i) + 's';
        el.classList.add('in');
      });
    });
  }

  /* ===== 唯一主任务卡 ===== */
  function renderMainCard(diagDone, curStage, stagesList, pathState, pstat) {
    if (!diagDone || !curStage) {
      const welcomed = store.get('coach_intro');
      return '<section class="card task-card">'
        + '<div class="card-title">' + icon('target', 14) + '先测起点（10 题 · 3 分钟）</div>'
        + '<div class="task-q">诊断完，首页只给你一个任务；按真实水平排队，不瞎练。</div>'
        + '<div class="btn-row" style="margin-top:12px">'
        + '<button class="btn btn-primary" id="diagBtn">开始诊断</button>'
        + (welcomed ? '' : '<button class="btn btn-ghost" id="welcomeSkip">先逛逛</button>')
        + '</div></section>';
    }
    const progress = pathState.quests_in_stage;
    const dots = [];
    for (let i = 0; i < Path.QUESTS_PER_STAGE; i++) {
      dots.push('<i class="q-dot' + (i < progress ? ' on' : '') + '"></i>');
    }
    // 真实达标数据（量化通关：不再"点一下就过"）
    const goal = (pstat && pstat.stages || []).find((s) => s.id === curStage.id);
    const curN = goal ? goal.cur : 0, needN = goal ? goal.need : 1, unit = goal ? goal.unit : '';
    const pct = goal ? Math.round(goal.progress * 100) : 0;
    const goalDone = goal ? goal.done : false;
    const pctTxt = Math.min(pct, 100) + '%';
    const dotsMarkup = (goal && goal.metric === 'words')
      ? '<div class="goal-bar"><div class="goal-fill" style="width:' + pctTxt + '"></div></div>'
      + '<div class="goal-num">' + curN + ' / ' + needN + ' ' + unit + '</div>'
      : dots.join('');
    return '<section class="card task-card">'
      + '<div class="card-title">' + icon('target', 14) + '今日任务 · 第 ' + curStage.id + ' 关 · ' + esc(curStage.title) + '</div>'
      + '<div class="task-row">'
      + '<div class="task-q">' + esc(curStage.quest) + '</div>'
      + '<a class="btn btn-primary" id="startStage" href="' + esc(curStage.deep_link || curStage.href || '/practice?tab=exam') + '">开始</a>'
      + '</div>'
      + '<div class="task-goal">' + dotsMarkup + '</div>'
      + '<div class="task-meta">达标 ' + pctTxt + ' · 已打卡 ' + pathState.total_quests + ' 次 · 本关 ' + progress + ' / ' + Path.QUESTS_PER_STAGE
      + ' · ' + curStage.score_from + '→' + curStage.score_to + ' 分</div>'
      + (goalDone
        ? '<button class="btn btn-ok" id="questDone" style="margin-top:10px">' + icon('check', 14) + '达标了，打卡升进度</button>'
        : '<button class="btn btn-ghost" id="questDone" disabled style="margin-top:10px">还差 ' + Math.max(0, needN - curN) + ' ' + unit + '</button>')
      + '</section>';
  }

  /* ===== 单词补给卡 ===== */
  /* 统一口径: 背单词池(核心) vs 词库全量 · 本次计划 · 今日已完成 */
  function wordStatsLine(dd, ov, revN, newWordN) {
    if (!dd) return "";
    const t = (ov && ov.today) || {};
    const rDone = t.review_count || 0, nDone = t.new_count || 0;
    const pct = Math.round(((dd.learned_pool || 0) / Math.max(1, dd.pool || 1)) * 100);
    return '<div class="card mt14 stat-bar">'
      + '<div class="stat-group"><span class="k">背单词池</span>'
      + '核心 <b>' + (dd.pool || 0) + '</b> 词 · 已学 <b>' + (dd.learned_pool || 0) + '</b>（' + pct + '%）'
      + '<span class="sep">|</span>词库全量 <b>' + (dd.total || 0) + '</b> 词</div>'
      + '<div class="stat-group"><span class="k">本次</span><b>' + (revN + newWordN) + '</b> 张'
      + '（复习 <b>' + revN + '</b> + 新词 <b>' + newWordN + '</b>）'
      + '<span class="sep">|</span>未来 7 天待复习 <b>' + (dd.upcoming || 0) + '</b>'
      + '<span class="sep">|</span>今日已完成 复习 <b>' + rDone + '</b> · 新词 <b>' + nDone + '</b></div>'
      + '</div>';
  }

  /* 学习记录卡: 全历史每日总卡数汇总(热力图) */
  function historyCard(h) {
    if (!h || !h.days || !h.days.length) return "";
    const map = {};
    h.days.forEach(function (d) { map[d.date] = d.new_count + d.review_count; });
    const firstD = new Date(h.days[0].date + "T00:00:00");
    const lastD = new Date(h.days[h.days.length - 1].date + "T00:00:00");
    const dow0 = (firstD.getDay() + 6) % 7;   // 周一=0
    const start = new Date(firstD); start.setDate(start.getDate() - dow0);
    const cols = Math.ceil((lastD - start) / 86400000 / 7) + 1;
    const fmt = function (d) { return d.toISOString().slice(0, 10); };
    const lvl = function (n) { if (!n) return 0; if (n <= 20) return 1; if (n <= 50) return 2; if (n <= 100) return 3; return 4; };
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
    return '<div class="card card-pad mt14"><div class="card-title">' + icon("calendar", 15) + " 学习记录 · 单词卡汇总</div>"
      + '<div class="flex-between flex-wrap mt8" style="gap:8px">'
      + '<span class="fs12 dim">累计 <b>' + h.total_days + '</b> 天 · <b>' + h.total_cards + '</b> 张卡（新词 ' + h.total_new + ' + 复习 ' + h.total_review + '）· 日均 ' + avg + ' 张</span>'
      + '<span class="fs11 faint">' + h.days[0].date + ' → ' + h.days[h.days.length - 1].date + "</span>"
      + "</div>"
      + '<div class="hist-scroll mt10" tabindex="0" role="group" aria-label="学习记录热力图，按天显示背卡数量">'
      + '<div class="hist-grid">' + rows + "</div></div>"
      + '<div class="fs11 faint mt8">浅 → 深 = 每天背卡数从少到多</div></div>';
  }

  /* ===== 今天这一轮（首页主卡） ===== */
  function renderWordCard(hasWords, revN, newWordN, wordMin, dk, chips, diagDone, lv, plan) {
    const total = revN + newWordN;
    return '<section class="card today-card">'
      + '<div class="tc-top">'
      + '<div>'
      + '<div class="tc-kicker">Today\'s session</div>'
      + '<div class="tc-num"><b>' + (hasWords ? total : 0) + '</b><span>'
      + (hasWords ? '张卡本轮 · 约 ' + wordMin + ' 分钟' : '今日已清完') + '</span></div>'
      + '</div>'
      + '<div class="tc-actions">'
      + (hasWords
        ? '<a class="btn btn-primary" id="ctaWords" href="/study?deck=' + dk + '">开始这一轮</a>'
        : '<a class="btn btn-ghost" href="/vocab">浏览词库</a>')
      + '</div></div>'
      + '<div class="tc-split">'
      + '<div><b>' + revN + '</b><span>本轮复习</span></div>'
      + '<div><b>' + newWordN + '</b><span>新词</span></div>'
      + '<div><b>~' + wordMin + '</b><span>分钟</span></div>'
      + (lv ? '<div><b class="amber">L' + lv.level + '</b><span>当前等级</span></div>' : '')
      + '</div>'
      + (chips ? '<div class="tc-deck"><span style="font-size:10.5px;color:var(--faint);margin-right:2px">词库</span><div class="chips" id="deckChips">' + chips + '</div></div>' : '')
      + '<div class="tc-hint">'
      + (diagDone ? '复习优先，新词按基础 → 核心 → 提高' : '先做起点诊断；想热身也可以先背几个')
      + (plan ? ' · 延迟 <b>' + (plan.delayed && plan.delayed.pending) + '</b> 项 · 薄弱 <b>' + (plan.weak && plan.weak.total) + '</b> 词' : '')
      + (plan ? ' · <a href="/#ability" style="color:var(--accent)">今日任务详情</a>' : '')
      + '</div>'
      + '</section>';
  }

  function quickCard(ic, tone, t, sub, href) {
    return '<a class="card quick-card" href="' + href + '"><span class="q-ic ' + tone + '">' + icon(ic, 19) + '</span>'
      + '<span class="q-t">' + t + '</span><span class="q-s">' + sub + '</span></a>';
  }

  /* 侧栏：继续做什么 */
  function renderQuickLinks() {
    const rows = [
      ['rotate', '错题本', '/wrongs'],
      ['book', '语法教程', '/tutorials'],
      ['target', '练习', '/practice'],
      ['pencil', '写作翻译', '/essay']
    ];
    return '<div class="card" style="padding:14px 16px">'
      + '<div class="ws-sec">继续做什么</div>'
      + rows.map(function (r) {
          return '<a class="link-row" href="' + r[2] + '">' + icon(r[0], 13)
            + '<span class="grow">' + r[1] + '</span>' + icon('chevR', 12) + '</a>';
        }).join('')
      + '</div>';
  }

  /* 倒计时小卡（侧栏） */
  function renderCdBanner(cd) {
    const exams = cd ? cd.exams.filter((e) => !e.passed) : [];
    if (!exams.length) return '';
    const e = exams[0];
    return '<div class="card cd-mini">'
      + '<div class="ws-sec">考试倒计时</div>'
      + '<div class="n"><b>' + e.days_left + '</b><span>天</span></div>'
      + '<div class="t">' + esc(e.name) + ' · ' + e.exam_date + '</div>'
      + '</div>';
  }

  document.addEventListener('click', async (ev) => {
    if (ev.target.closest('#cdAdd')) {
      const name = $('cdName').value.trim(), date = $('cdDate').value;
      if (!name || !date) { toast('请填写考试名称和日期', 'err'); return; }
      try {
        await apiPost('/api/exam-countdown', { name, exam_date: date, exam_type: 'zhuanshengben' });
        toast('倒计时已设置', 'ok'); sfx.play('correct');
        setTimeout(() => location.reload(), 500);
      } catch (e) { toast(e.message, 'err'); }
    }
  });

  document.addEventListener('click', async (e) => {
    const diag = e.target.closest('#diagBtn');
    if (diag) { store.set('coach_intro', '1'); Path.runDiagnostic(() => location.reload()); return; }
    const qd = e.target.closest('#questDone');
    if (qd) {
      const sts = await Path.stages();
      const res = await Path.completeQuest(sts);
      // 不刷新页面：弹窗反馈，关闭后原地重渲染
      showQuestModal(res, () => reloadHome());
      return;
    }
  });

  /* 打卡结果弹窗（成功/升段/未达标/已打过） */
  function showQuestModal(res, onClose) {
    const ok = res && res.ok;
    const ic = ok ? (res.type === 'levelup' || res.type === 'top' ? 'award' : 'check') : 'alert';
    const cls = ok ? 'ok' : 'warn';
    const mask = document.createElement('div');
    mask.className = 'modal-mask';
    mask.innerHTML = '<div class="modal quest-modal">'
      + '<div class="qm-icon ' + cls + '">' + icon(ic, 30) + '</div>'
      + '<div class="qm-title">' + esc(res.title || '') + '</div>'
      + '<div class="qm-desc">' + esc(res.desc || '') + '</div>'
      + '<button class="btn btn-primary btn-block" id="qmOk">' + (ok ? '太好了' : '知道了') + '</button>'
      + '</div>';
    document.body.appendChild(mask);
    mask.onclick = (ev) => { if (ev.target === mask) { close(); } };
    mask.querySelector('#qmOk').onclick = () => { close(); };
    function close() {
      mask.remove();
      sfx.play('tap');
      onClose && onClose();
    }
  }

  /* 原地重渲染首页（不刷新页面） */
  function reloadHome() {
    app.innerHTML = skeletonCards(4, 110);
    Promise.all([
      apiGet('/api/stats/overview').catch(() => null),
      apiGet('/api/stats/due').catch(() => null),
      apiGet('/api/exam-countdown').catch(() => null),
      apiGet('/api/path/stages').catch(() => null),
      apiGet('/api/path/status').catch(() => null),
      apiGet('/api/stats/level').catch(() => null),
      apiGet('/api/stats/history').catch(() => null),
    ]).then((rs) => {
      renderAll(rs[0], rs[1], rs[2], rs[3], rs[4], rs[5], rs[6]);
    });
  }
})();

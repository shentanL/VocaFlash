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
  ]).then((rs) => {
    const ov = rs[0], due = rs[1], cd = rs[2], stages = rs[3], pstat = rs[4];
    renderAll(ov, due, cd, stages, pstat, rs[5], rs[6]);
  });

  function deckKey(due) {
    let k = store.get("deck", "zhuanshengben");
    const decks = due ? due.decks.filter((d) => d.key !== "cartoon") : [];
    if (decks.length && !decks.some((d) => d.key === k)) k = decks[0].key;
    return k;
  }

  function renderAll(ov, due, cd, stages, pstat, lv, hist) {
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

    // 数量跟随各词库配额（专升本固定 15/15，其它按等级递进；后端 stats/due 已带）
    const capNew = ddeck ? (ddeck.new_daily || 5) : (lv ? lv.new_daily : 5);
    const capRev = ddeck ? (ddeck.review_daily || 12) : (lv ? lv.review_daily : 12);
    const newWordN = Math.min(newN, capNew);
    // 复习量达标 = review_daily(到期不足从已学词补足, 2026-09 用户拍板 70:30/50:25)——不再 min(dueN, ...) 否则显示"今天到期"归零
    const revN = capRev;
    const hasWords = revN > 0 || newWordN > 0;
    const wordMin = Math.max(1, Math.round((revN + newWordN) * 0.35));
    const today = new Date().toLocaleDateString("zh-CN", { month: "long", day: "numeric", weekday: "long" });

    app.innerHTML =
      '<div class="home-stage">'
      + '<div class="aurora a1"></div><div class="aurora a2"></div><div class="aurora a3"></div>'

      + '<header class="home-hero-head">'
      + '<div class="greet-line"><span class="greet-dot"></span><span class="greet-word">' + greet + '</span></div>'
      + '<div class="greet-sub">' + today + ' · 当前词库：' + esc(DECK_NAMES[dk] || '') + '</div>'
      + '</header>'

      + renderCdBanner(cd)

      + (progressLoad("study") ? '<div class="resume-bar card mb14"><span class="q-ic tone-blue">' + icon("rotate", 17) + '</span>'
        + '<span class="grow rb-t">上次背单词学到一半，继续把剩下的啃完？</span>'
        + '<a class="btn btn-blue" href="/study">' + icon("play", 14) + '继续</a></div>' : '')

      + renderMainCard(diagDone, curStage, stagesList, pathState, pstat)

      + renderWordCard(hasWords, revN, newWordN, wordMin, dk, chips, diagDone, lv)
      + wordStatsLine(ddeck, ov, revN, newWordN)
      + historyCard(hist)

      + '<div id="volZone"></div>'
      + '</div>';
    renderVol();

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
        + '<div class="flex-between flex-wrap" style="align-items:flex-end;gap:10px">'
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
        if (r1) r1.textContent = Math.min(d ? d.due : 0, Math.max(5, Math.min(_cr, _nn * 2 + 3)));
        const cm = $('ctaMicro'); if (cm) cm.href = '/study?deck=' + k + '&mode=micro';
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
      return '<section class="home-panel home-reveal main-panel">'
        + '<div class="panel-glow"></div>'
        + '<div class="panel-inner">'
        + '<div class="kicker"><span class="kicker-line"></span>从 46 分到 146 分<span class="kicker-line"></span></div>'
        + '<h2 class="main-title">你的通关路径</h2>'
        + (welcomed ? '' : '<div class="home-welcome">' + icon('heart', 14) + ' 这儿没有老师骂你。8 个阶段，一次只做一件事；错了只进本子不挨骂，错了才长分。</div>')
        + '<p class="main-desc">先花 3 分钟做 10 题起点诊断，我按你的真实水平排好队——诊断完，首页只给你一个任务，照着做就行。</p>'
        + '<div class="path-chain home-path">' + Path.pathHTML(stagesList, pathState) + '</div>'
        + '<button class="btn btn-primary btn-lg btn-block mt14 home-cta" id="diagBtn">' + icon('flag', 16) + '测一下我的起点（10 题 · 约 3 分钟）</button>'
        + (welcomed ? '' : '<button class="btn btn-ghost btn-block mt8" id="welcomeSkip">' + icon('eye', 14) + '先逛逛，不测</button>')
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
    return '<section class="home-panel home-reveal main-panel">'
      + '<div class="panel-glow"></div>'
      + '<div class="panel-inner">'
      + '<div class="stage-badge"><span class="sb-num">' + curStage.id + '</span><span class="sb-tag">第 ' + curStage.id + ' 关</span>'
      + '<span class="sb-score">' + curStage.score_from + ' → ' + curStage.score_to + ' 分</span></div>'
      + '<h2 class="main-title">' + esc(curStage.title) + '</h2>'
      + '<div class="why-box">' + icon('bulb', 14) + ' 为什么做这个：' + esc(curStage.why) + '</div>'
      + '<div class="quest-box home-quest">'
      + '<div class="q-ic tone-gold">' + icon('target', 18) + '</div>'
      + '<div class="grow"><div class="fs14 quest-label">今日唯一任务</div>'
      + '<div class="dim fs13">' + esc(curStage.quest) + '</div></div>'
      + '<div class="goal-zone">' + dotsMarkup + '</div></div>'
      + '<div class="quest-actions">'
      + '<a class="btn btn-primary btn-lg home-cta" id="startStage" href="' + esc(curStage.deep_link || curStage.href || '/practice?tab=exam') + '">' + icon('play', 15) + '开始今日任务</a>'
      + (goalDone
        ? '<button class="btn btn-ok" id="questDone">' + icon('check', 15) + '达标了，打卡升进度</button>'
        : '<button class="btn btn-ghost" id="questDone" disabled>' + icon('lock', 14) + '还差 ' + Math.max(0, needN - curN) + ' ' + unit + '</button>')
      + '</div>'
      + '<div class="meta-line">已打卡 ' + pathState.total_quests + ' 次 · 本关进度 ' + progress + ' / ' + Path.QUESTS_PER_STAGE + ' · 当前达标 ' + pctTxt + '</div>'
      + '<div class="path-chain home-path">' + Path.pathHTML(stagesList, pathState) + '</div>'
      + '</div></section>';
  }

  /* ===== 单词补给卡 ===== */
  /* 统一口径: 背单词池(核心) vs 词库全量 · 本次计划 · 今日已完成 */
  function wordStatsLine(dd, ov, revN, newWordN) {
    if (!dd) return "";
    const t = (ov && ov.today) || {};
    const rDone = t.review_count || 0, nDone = t.new_count || 0;
    return '<div class="card card-pad mt14" style="padding:12px 14px">'
      + '<div class="flex-between flex-wrap" style="gap:10px">'
      + '<span class="fs12 dim">背单词池 <b style="color:var(--primary)">核心 ' + (dd.pool || 0) + ' 词</b>（已学 ' + (dd.learned_pool || 0) + ' · ' + Math.round(((dd.learned_pool || 0) / Math.max(1, dd.pool || 1)) * 100) + '%）· 词库全量 ' + (dd.total || 0) + ' 词<span class="fs11">（浏览可见全量）</span></span>'
      + '<span class="fs12 dim">本次 <b>' + (revN + newWordN) + '</b> 张（复习 ' + revN + ' + 新词 ' + newWordN + '）· 未来 7 天待复习 <b>' + (dd.upcoming || 0) + '</b> · 今日已完成：复习 ' + rDone + ' · 新词 ' + nDone + '</span>'
      + '</div></div>';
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
      + '<div class="hist-grid mt10">' + rows + "</div>"
      + '<div class="fs11 faint mt8">浅 → 深 = 每天背卡数从少到多</div></div>';
  }

  function renderWordCard(hasWords, revN, newWordN, wordMin, dk, chips, diagDone, lv) {
    const label = diagDone ? '单词补给' : '背单词';
    const note = diagDone
      ? '通关任务优先。单词是每天的稳定补给：先复习到期的，再学新词，保持手感。'
      : '先做上面的起点诊断；想先热热身，也可以顺手背几个词。';
    return '<section class="home-panel home-reveal supply-panel">'
      + '<div class="panel-inner">'
      + '<div class="flex-between flex-wrap" style="gap:8px">'
      + '<div class="supply-title">' + icon('layers', 16) + label
      + (hasWords ? ' <span class="pill blue">本次 ' + (revN + newWordN) + ' 张：复习 ' + revN + ' + 新词 ' + newWordN + '</span>' : ' <span class="pill">今日无待办</span>')
      + (lv ? ' <span class="pill gold" title="学习等级：每日新词 ' + lv.new_daily + ' · 复习 ' + lv.review_daily + '">' + lv.title + '</span>' : '')
      + '</div>'
      + (chips ? '<div class="chips" id="deckChips">' + chips + '</div>' : '')
      + '</div>'
      + (hasWords
        ? '<div class="flex-between flex-wrap mt12" style="align-items:center;gap:10px">'
          + '<div class="fs13 dim">' + note + '</div>'
          + '<div class="btn-row" style="margin:0">'
          + '<a class="btn btn-blue" id="ctaWords" href="/study?deck=' + dk + '">' + icon('play', 14) + '开始 · 约 ' + wordMin + ' 分钟</a>'
          + '<a class="fs12" id="ctaMicro" href="/study?deck=' + dk + '&mode=micro" style="color:var(--dim);text-decoration:none;white-space:nowrap">' + icon('zap', 12) + ' 2 分钟闪电学</a>'
          + '</div></div>'
        : '<div class="fs12 dim mt10">' + note + '</div>')
      + '</div></section>';
  }

  function quickCard(ic, tone, t, sub, href) {
    return '<a class="card quick-card" href="' + href + '"><span class="q-ic ' + tone + '">' + icon(ic, 19) + '</span>'
      + '<span class="q-t">' + t + '</span><span class="q-s">' + sub + '</span></a>';
  }

  /* 倒计时横幅 */
  function renderCdBanner(cd) {
    const exams = cd ? cd.exams.filter((e) => !e.passed) : [];
    if (!exams.length) return '';
    const e = exams[0];
    return '<div class="cd-banner home-reveal"><div class="cd-orbit"></div>'
      + '<div class="cd-n num">' + e.days_left + '</div>'
      + '<div class="grow"><div class="cd-t">天后 · ' + esc(e.name) + '</div>'
      + '<div class="cd-s">' + e.exam_date + ' · 每天一轮，稳步到 146</div></div>'
      + icon('flag', 26) + '</div>';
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

/* 2026-09 兜底: 旧版 app.js 无 coloredWords(缓存)时回退纯文本, 防例句/文章渲染崩 */
if (typeof window.coloredWords !== "function") { window.coloredWords = function (en) { try { return esc(en); } catch (e) { return String(en == null ? "" : en); } }; }
﻿/* 背单词 — 闪卡学习流（单屏单任务 / 翻面 / 即时反馈 / 连胜激励 / 完成庆祝） */
(function () {
  const app = $("app");
  const qs = new URLSearchParams(location.search);
  let deck = qs.get("deck") || store.get("deck", "zhuanshengben");
  let mode = qs.get("mode") === "battle" ? "battle" : qs.get("mode") === "spelling" ? "spelling" : qs.get("mode") === "bedtime" ? "bedtime" : "normal";
  let session = null, cards = [], idx = 0, flipped = false, answering = false, cardShownAt = 0;
  let gateTries = 0, gatePassed = false, gateFailed = false, gateSpelling = "", gateReason = "";   // 拼写门禁（复习卡先拼后翻）
  let allCards = null;   // 本轮全部原始卡（续学后用于背诵默写，不能只剩没背完的）
  let celebrateCtx = null;   // 完成页上下文(f/dictCards/sess), 供一意多词退出时恢复完成页
  let exIdx = 0;                // 例句沉浸：当前例句序号
  let weakWords = [];           // 本组答错/模糊的词（不背单词式错词重练）
  let battleListenRef = null;               // 热血打字：L 键听发音的当前钩子
  let spellListenRef = null;                // 拼写训练：L 键听发音的当前钩子
  let spellSlowOn = false;                  // 拼写训练：慢速发音开关
  let spellWrong = [];                      // 拼写训练：本轮拼错的词（含正确拼写）
  let spellModeChoice = store.get("spell_mode", "hint") === "blind" ? "blind" : "hint";  // 全盲/半盲：开始前选好，本轮锁定
  let autoSpeakSeq = 0;               // 自动发音序号：防止旧音频的例句续播串到新卡
  const battleAuto = qs.get("mode") === "battle" && qs.get("setup") !== "1";

  /* ---------- 入口页 ---------- */
  function renderEntry() {
    session = null; battleListenRef = null; spellListenRef = null;
    allCards = null; cards = []; idx = 0;
    focusMode(false);
    document.body.classList.remove("study-focus-page", "study-bedtime");
    document.body.classList.add("study-studio-page");
    app.innerHTML = '<div class="ss-head">'
      + '<div><div class="ss-kicker">STUDY STUDIO</div><h1>标准学习</h1></div>'
      + '<a class="ss-head-link" href="/vocab">' + icon("library", 14) + ' 词库浏览</a></div>'
      + '<div class="ss-grid">'
      + '<section class="ss-main ws-card">'
      + '<div class="ss-main-top"><div><div class="ss-label">当前词库</div>'
      + '<div class="ss-deck"><span id="deckTitle">选择词库</span> <span class="pill gold" id="deckHint" style="display:none"></span></div></div>'
      + '<div class="ss-level" id="studioLevel">Lv.–</div></div>'
      + '<div class="ss-stats">'
      + '<div><small>今日目标</small><b id="studioTarget">—</b></div>'
      + '<div><small>新词</small><b id="studioNew">—</b></div>'
      + '<div><small>复习</small><b id="studioRev">—</b></div>'
      + '<div><small>待学队列</small><b id="studioDue">—</b></div></div>'
      + '<div class="ss-progress"><div class="ss-bar"><i id="studioPctBar"></i></div><b id="studioPct">—</b></div>'
      + '<button type="button" class="ss-start" id="modeNormal">' + icon("play", 26) + '<span>开始学习</span>'
      + '<span class="ss-start-chev">' + icon("chevR", 22) + icon("chevR", 22) + '</span></button>'
      + '<div id="pendingZone"></div>'
      + '<div class="ss-deck-box"><div class="ss-box-title">' + icon("library", 14) + ' 切换词库</div><div id="deckLine"></div>'
      + '<div class="chips" id="deckChips">' + skeletonChips() + '</div></div>'
      + '</section>'
      + '<aside class="ss-side">'
      + '<div class="ss-side-title">今日安排</div>'
      + '<div id="rhythmCard"></div>'
      + '<div class="card card-pad ss-d21" id="day21Card">' + day21Skeleton() + '</div>'
      + '<div id="studyOverview"></div>'
      + '</aside></div>'
      + '<section class="ss-modes">'
      + '<div class="ss-mode-group"><div class="ss-group-t">核心学习</div><div class="ss-mode-row">'
      + '<button type="button" class="ss-mode-card primary" id="modeNormalCard"><span class="ss-ic blue">' + icon("layers", 19) + '</span><span class="ss-mt">标准学习<em>主流程</em></span><span class="ss-ms">今日词卡 · 四档记忆判断</span></button>'
      + '<div class="ss-mode-card spell-mode" id="modeSpell" role="button" tabindex="0"><span class="ss-ic green">' + icon("pencil", 19) + '</span><span class="ss-mt">拼写训练</span><span class="ss-ms">听音写词 · 半盲 / 全盲</span>'
      + '<div class="ss-spell-chips chips" id="spellModeChips"><button class="chip' + (spellModeChoice === "hint" ? " active" : "") + '" data-m="hint" type="button">半盲 · 提示字母</button><button class="chip' + (spellModeChoice === "blind" ? " active" : "") + '" data-m="blind" type="button">全盲 · 全靠听</button></div></div>'
      + '</div></div>'
      + '<div class="ss-mode-group"><div class="ss-group-t">语言应用</div><div class="ss-mode-row">'
      + '<button type="button" class="ss-mode-card" id="modeTranslate"><span class="ss-ic blue">' + icon("type", 19) + '</span><span class="ss-mt">句子翻译</span><span class="ss-ms">英译汉 / 汉译英 · 逐句精判</span></button>'
      + '<button type="button" class="ss-mode-card" id="modePhrase"><span class="ss-ic gold">' + icon("link", 19) + '</span><span class="ss-mt">固定搭配</span><span class="ss-ms">短语与表达 · 例句与判定</span><span id="phrMini" class="ss-phr"></span></button>'
      + '</div></div>'
      + '<div class="ss-mode-group"><div class="ss-group-t">巩固与挑战</div><div class="ss-mode-row">'
      + '<button type="button" class="ss-mode-card night" id="modeBedtime"><span class="ss-ic night">' + icon("moon", 19) + '</span><span class="ss-mt">睡前巩固</span><span class="ss-ms">安静夜读 · 只过今日顽固词</span></button>'
      + '<button type="button" class="ss-mode-card" id="modeBattle"><span class="ss-ic red">' + icon("swords", 19) + '</span><span class="ss-mt">热血打字</span><span class="ss-ms">闯关 / 无尽 · 拼写对战</span></button>'
      + '</div></div>'
      + '</section>';
    Promise.all([
      apiGet("/api/stats/due"),
      apiGet("/api/stats/level").catch(() => null),
    ]).then(([_due, lv]) => {
      const d = _due;
      const merged = d && d.merged_round2 && d.merged_round2.active ? d.merged_round2 : null;
      // 本次量按各词库配额（专升本一轮 50，其它等级递进；stats/due 已带）
      const planOf = (x) => {
        const nNew = Math.min(x.new, x.new_daily || 5);
        // 每轮固定目标：专升本 50 张，其它 新词配额 + 复习配额；新词不足由复习补足
        const tt = (x.key === "zhuanshengben") ? 50 : ((x.new_daily || 5) + (x.review_daily || 12));
        return { n: nNew, r: Math.max(0, tt - nNew) };
      };
      const decks = d.decks.filter((x) => x.key !== "cartoon");   // 美漫生词不进背单词/拼写训练
      if (!decks.some((x) => x.key === deck)) deck = decks[0].key;
      const mergedKeys = merged ? (merged.decks || []) : [];
      const isMergedKey = (k) => mergedKeys.includes(k);
      const mergedDeckObjs = decks.filter((x) => isMergedKey(x.key));
      const mergedPool = mergedDeckObjs.reduce((s, x) => s + (x.pool || 0), 0);
      const mergedCovered = mergedDeckObjs.reduce((s, x) => s + (x.learned_pool || 0), 0);
      const mergedDue = mergedDeckObjs.reduce((s, x) => s + (x.due || 0), 0);
      const mergedSelected = !!(merged && isMergedKey(deck));
      const _deckTitle = $("deckTitle"), _deckHint = $("deckHint");
      if (_deckTitle) _deckTitle.textContent = merged ? "学习池 · 二轮合并" : "选择词库";
      if (_deckHint) {
        _deckHint.style.display = merged ? "inline-block" : "none";
        _deckHint.textContent = merged ? "中考 + 专升本核心" : "";
      }
      // P2-1 词书闯关线: 按 中考→专升本→四级 顺序给进度, 推荐打当前最薄的一本(不硬锁)
      const ORDER = ["zhongkao", "zhuanshengben", "cet4"];
      const line = decks.filter((x) => ORDER.indexOf(x.key) >= 0)
        .sort((a, b) => ORDER.indexOf(a.key) - ORDER.indexOf(b.key));
      // 进度按背单词池(核心)计: 池内已学 / 池大小(2026-09 用户拍板)
      const pct = (x) => Math.round(((x.learned_pool || 0) / Math.max(1, x.pool || x.total || 1)) * 100);
      const curWeak = line.find((x) => pct(x) < 60);
      const stepHtml = (x) => {
        const p = pct(x);
        return '<div class="deck-step' + (x.key === deck ? " on" : "") + (p >= 60 ? " done" : "") + '" style="flex:1;min-width:0">'
          + '<div class="fs12" style="font-weight:800;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">' + esc(x.name) + (p >= 60 ? " " + icon("check", 12) : "") + "</div>"
          + '<div class="deck-pbar"><i style="width:' + Math.min(100, p) + '%"></i></div>'
          + '<div class="fs11 dim mono" title="背单词池内已学 / 池大小（含跨库已学）">' + (x.learned_pool || 0) + "/" + (x.pool || 0) + " · " + p + "%</div></div>";
      };
      if (merged) {
        const mergeSeg = '<div class="deck-step' + (mergedSelected ? " on" : "") + '" style="flex:1.5;min-width:0">'
          + '<div class="fs12" style="font-weight:800;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">' + icon("layers", 12) + " 中考 + 专升本核心</div>"
          + '<div class="deck-pbar"><i style="width:' + Math.min(100, Math.round(mergedCovered / Math.max(1, mergedPool) * 100)) + '%"></i></div>'
          + '<div class="fs11 dim mono" title="首轮已学覆盖 / 合并池大小（不是第二轮复习进度）">首轮已学 ' + mergedCovered + "/" + mergedPool + "</div></div>";
        const otherSegs = line.filter((x) => !isMergedKey(x.key)).map(stepHtml).join("");
        const parts = mergedDeckObjs.map((x) => esc(x.name) + " " + (x.pool || 0)).join(" + ");
        let hint = "";
        if (!mergedSelected && curWeak && curWeak.key !== deck) {
          hint = '<div class="fs12 mt8" style="color:var(--accent)">' + icon("compass", 12)
            + " 建议先学 <b>" + esc(curWeak.name) + "</b>（" + pct(curWeak) + "%）</div>";
        }
        const mergeNote = '<div class="fs12 mt8" style="color:var(--accent)">' + icon("layers", 12)
          + " 合并复习 · 今日到期 " + mergedDue + " 词</div>";
        const poolNote = '<div class="fs12 dim mt8">' + parts + " = " + mergedPool + " 词" + (mergedSelected ? " · 一轮复习两池" : "") + "</div>";
        $("deckLine").innerHTML = '<div class="deck-line mb8">' + mergeSeg + otherSegs + "</div>" + hint + mergeNote + poolNote;
      } else if (line.length > 1) {
        let segs = line.map(stepHtml).join("");
        let hint = "";
        if (curWeak && curWeak.key !== deck) {
          hint = '<div class="fs12 mt8" style="color:var(--accent)">' + icon("compass", 12)
            + " 建议先学 <b>" + esc(curWeak.name) + "</b>（" + pct(curWeak) + "%）</div>";
        }
        const _cur = line.find((x) => x.key === deck) || {};
        const _cross = _cur.cross_deck_learned || 0;
        const poolNote = '<div class="fs12 dim mt8">核心池 ' + (_cur.learned_pool || 0) + ' / ' + (_cur.pool || 0)
          + (_cross ? '（含跨库 ' + _cross + '）' : '') + '</div>';
        $("deckLine").innerHTML = '<div class="deck-line mb8">' + segs + "</div>" + hint + poolNote;
      }
      let chips = "";
      if (merged) {
        chips += '<button class="chip' + (mergedSelected ? " active" : "") + '" data-k="zhuanshengben"'
          + ' title="标准学习将合并：中考池 + 专升本核心池">' + icon("layers", 12)
          + " 中考 + 专升本核心 · 合并复习</button>";
      }
      decks.forEach((x) => {
        if (merged && isMergedKey(x.key)) return;
        const p = planOf(x);
        chips += '<button class="chip' + (x.key === deck ? " active" : "") + '" data-k="' + x.key + '"'
          + ' title="本次：复习 ' + p.r + ' 张 + 新词 ' + p.n + ' 张 = 共 ' + (p.r + p.n) + ' 张">'
          + esc(x.name) + " · 本次 " + (p.r + p.n) + " 张</button>";
      });
      $("deckChips").innerHTML = chips;
      document.querySelectorAll("#deckChips .chip").forEach((c) => {
        c.onclick = () => {
          deck = c.dataset.k; store.set("deck", deck);
          document.querySelectorAll("#deckChips .chip").forEach((y) => y.classList.toggle("active", y === c));
          sfx.play("tap"); checkPending();
        };
      });
      const curDk = decks.find((x) => x.key === deck) || decks[0] || {};
      const cp = planOf(curDk);
      const setT = (id, txt) => { const e = $(id); if (e) e.textContent = txt; };
      setT("studioTarget", (cp.n + cp.r) + " 张");
      setT("studioNew", cp.n + " 张");
      setT("studioRev", cp.r + " 张");
      setT("studioDue", (curDk.due || 0) + " 词");
      const poolPct = Math.round(((curDk.learned_pool || 0) / Math.max(1, curDk.pool || curDk.total || 1)) * 100);
      const pbar = $("studioPctBar"); if (pbar) pbar.style.width = Math.min(100, poolPct) + "%";
      setT("studioPct", poolPct + "%");
      if ($("studioLevel") && lv) $("studioLevel").textContent = "Lv." + lv.level;
      checkPending();
    }).catch(() => { $("deckChips").innerHTML = '<span class="dim fs13">后端未连接</span>'; });
    apiGet("/api/phrase/stats").then((ps) => {
      const el = $("phrMini");
      if (!el || !ps) return;
      const total = ps.total_phrases || 496, learned = ps.learned || 0;
      const pct = Math.round(learned / Math.max(1, total) * 100);
      el.innerHTML = '<div class="pbar gold" style="height:6px;margin:4px 0"><div style="width:' + pct + '%"></div></div>'
        + '已学 ' + learned + ' / ' + total + ' · ' + pct + '% · 今日配额 ' + (ps.per_day || 20) + '（到期 ' + (ps.due || 0) + '）';
    }).catch(() => {});
    $("modeNormal").onclick = () => guardStart("normal");
    const _mnc = $("modeNormalCard"); if (_mnc) _mnc.onclick = () => guardStart("normal");
    const _mps = $("modeSpell"); if (_mps) _mps.onkeydown = (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); guardStart("spelling"); } };
    $("modeBattle").onclick = async () => { if (await guardCheck()) battleSetup(); };
    $("modePhrase").onclick = () => renderPhrase();

  /* 开新会话前检查未完成会话：有就二选一（继续上次 / 放弃并开始新的）。
     只有后端这一套 pending 机制，localStorage 进度存档不再渲染恢复条。 */
  async function guardCheck() {
    try {
      const p = await apiGet("/api/sessions/pending?deck_key=" + encodeURIComponent(deck));
      if (p && p.session_id) {
        const choice = await confirmDlg(
          "上次还没学完",
          "还剩 " + p.remaining + " 张卡（" + esc(p.label || "学习") + "）。开始新的会放弃上次进度，已答的会保留。",
          [["resume", "继续上次"], ["fresh", "开始新的"]]);
        if (choice === "resume") { resumeStudy(); return false; }
        if (choice !== "fresh") return false;
        try { await apiPost("/api/sessions/" + p.session_id + "/abandon"); } catch (e) {}
      }
    } catch (e) { /* 后端不可用时直接开新会话 */ }
    return true;
  }

  async function guardStart(m, newWords) {
    if (await guardCheck()) startSession(m, newWords);
  }

  /* 二选一确认弹窗（复用查词卡的 modal 样式），返回按钮 key 或 null */
  function confirmDlg(title, text, btns) {
    return new Promise((resolve) => {
      document.querySelectorAll(".modal-mask").forEach((x) => x.remove());
      const mask = document.createElement("div");
      mask.className = "modal-mask";
      mask.innerHTML = '<div class="modal" style="max-width:430px">'
        + '<div class="flex-between mb8"><b>' + esc(title) + "</b>"
        + '<button class="icon-btn" id="cdX">' + icon("x", 14) + "</button></div>"
        + '<div class="fs13 dim" style="line-height:1.6">' + text + "</div>"
        + '<div class="btn-row mt14" style="justify-content:flex-end;gap:8px">'
        + btns.map((b) => '<button class="btn ' + (b[0] === "resume" ? "btn-primary" : "btn-ghost")
          + '" data-a="' + b[0] + '">' + esc(b[1]) + "</button>").join("")
        + "</div></div>";
      document.body.appendChild(mask);
      const done = (v) => { mask.remove(); resolve(v); };
      mask.querySelector("#cdX").onclick = () => done(null);
      mask.onclick = (e) => { if (e.target === mask) done(null); };
      mask.querySelectorAll("[data-a]").forEach((b) => { b.onclick = () => done(b.dataset.a); });
    });
  }

  /* 中途退出续学：恢复今天进行中的未完成会话（后端为准） */
  async function resumeStudy() {
    try {
      const p = await apiGet("/api/sessions/pending?deck_key=" + encodeURIComponent(deck));
      if (p && p.session_id) {
        const r = await apiPost("/api/sessions/" + p.session_id + "/resume");
        mode = r.session_type === "spelling" ? "spelling" : r.session_type === "micro" ? "micro" : "normal";
        session = r; cards = r.cards; idx = 0;
        allCards = r.all_cards || null;   // 默写用全部卡
        progressSave("study", { deck: r.deck_key, mode: mode, idx: 0, total: cards.length });
        renderSession();
        toast("已恢复，剩 " + cards.length + " 张接着学", "ok", 2400);
        return;
      }
    } catch (e) { /* 会话失效（剩余卡都学过了）→ 开新轮 */ }
    toast("上次剩下的卡都已学完，为你开新的一轮", "gold", 2600);
    startSession("normal");
  }

  /* 续学入口条：只有后端 pending 这一条（不再与 localStorage 存档重复显示） */
  async function checkPending() {
    const zone = $("pendingZone"); if (!zone) return;
    try {
      const d = await apiGet("/api/sessions/pending?deck_key=" + encodeURIComponent(deck));
      if (!d.session_id) { zone.innerHTML = ""; return; }
      zone.innerHTML = '<div class="resume-bar card mb14"><span class="q-ic tone-gold">' + icon("rotate", 17) + "</span>"
        + '<span class="grow rb-t">上次还没学完 · ' + esc(d.label || "学习") + " · 剩 " + d.remaining + " 张卡，接着来（进度不丢）</span>"
        + '<button class="btn btn-blue" id="pendResume">' + icon("play", 14) + "继续上次</button>"
        + '<button class="icon-btn" id="pendAbandon" title="放弃上次进度">' + icon("x", 14) + "</button>"
        + "</div>";
      const pb = $("pendResume");
      if (pb) pb.onclick = () => { toast("正在恢复上次进度…", ""); resumeStudy(); };
      const pa = $("pendAbandon");
      if (pa) pa.onclick = async () => {
        try { await apiPost("/api/sessions/" + d.session_id + "/abandon"); toast("已放弃上次进度", "ok"); }
        catch (e) { toast(e.message, "err"); }
        checkPending();
      };
    } catch (e) { zone.innerHTML = ""; }
  }
    $("modeSpell").onclick = () => guardStart("spelling");
    const _mB = $("modeBedtime"); if (_mB) _mB.onclick = () => guardStart("bedtime");
    const _mT = $("modeTranslate"); if (_mT) _mT.onclick = () => renderTranslate();
    loadRhythm();
    document.querySelectorAll("#spellModeChips .chip").forEach((c) => {
      c.onclick = (ev) => {
        ev.stopPropagation();
        spellModeChoice = c.dataset.m; store.set("spell_mode", spellModeChoice);
        document.querySelectorAll("#spellModeChips .chip").forEach((y) => y.classList.toggle("active", y === c));
        sfx.play("tap");
      };
    });
    loadDay21();
    loadStudyOverview();
  }
  /* 背单词总览卡: 累计(全历史) + 今日(每日记录) + 今日背了哪些单词 */
  function loadStudyOverview() {
    Promise.all([
      apiGet("/api/stats/history").catch(() => null),
      apiGet("/api/stats/overview").catch(() => null),
      apiGet("/api/stats/today_words").catch(() => null),
    ]).then(function (rs) {
      const h = rs[0], ov = rs[1], tw = rs[2], z = $("studyOverview");
      if (!z) return;
      const t = (ov && ov.today) || {};
      const todayCards = (t.new_count || 0) + (t.review_count || 0);
      const acc = ((t.correct || 0) + (t.wrong || 0)) > 0
        ? Math.round((t.correct || 0) / ((t.correct || 0) + (t.wrong || 0)) * 100) : 0;
      const words = (tw && tw.words) || [];
      let wordChips = "";
      if (words.length) {
        const show = words.slice(0, 8);
        const rest = words.length - show.length;
        wordChips = '<div class="mt10" style="display:flex;align-items:center;gap:8px;flex-wrap:wrap">'
          + '<span class="fs12" style="color:var(--faint)">今日背了 <b style="color:var(--dim)">' + words.length + '</b> 个词</span>'
          + '<span style="display:inline-flex;gap:4px;flex-wrap:wrap">'
          + show.map(function (w) {
              return '<span class="chip mini' + (w.is_new ? ' gold' : '') + '" style="padding:2px 7px;font-size:11px"'
                + ' title="' + esc(w.meaning || "") + (w.is_new ? "（新词）" : "（复习）") + ' · 答对 ' + w.correct + '/' + w.total + '">'
                + esc(w.word) + "</span>";
            }).join("")
          + '</span>'
          + (rest > 0 ? '<a class="fs12" href="/history" style="color:var(--faint);text-decoration:none">全部 ' + words.length + ' →</a>' : '')
          + '</div>';
      }
      z.innerHTML = '<div class="card card-pad mt14"><div class="flex-between"><div class="card-title" style="margin:0">' + icon("book", 15) + " 背单词总览</div>"
        + '<a class="fs12" href="/history" style="color:var(--accent);font-weight:600">完整总览 →</a></div>'
        + '<div class="flex-between flex-wrap mt8" style="gap:8px">'
        + (h ? '<span class="fs12 dim">累计 <b>' + h.total_days + '</b> 天 · <b>' + h.total_cards + '</b> 张卡（新词 ' + h.total_new + ' + 复习 ' + h.total_review + '）</span>' : '')
        + '<span class="fs12 dim">今日已背 <b>' + todayCards + '</b> 张（新词 ' + (t.new_count || 0) + ' + 复习 ' + (t.review_count || 0) + '）'
        + (todayCards ? ' · 正确率 ' + acc + '%' : '') + '</span>'
        + '</div>'
        + wordChips
        + '</div>';
    });
  }
  function day21Skeleton() {
    return '<div class="card-title">' + icon("calendar", 17) + "21 天记忆计划</div>"
      + '<div class="sk" style="height:24px;width:100%"></div>'
      + '<div class="sk mt10" style="height:14px;width:58%"></div>';
  }
  function loadDay21() {
    Promise.all([apiGet("/api/stats/due"), apiGet("/api/stats/overview"),
                 apiGet("/api/stats/level").catch(() => null)]).then(function (r) {
      const due = r[0], ov = r[1], lv = r[2], card = $("day21Card");
      if (!card) return;
      const day = Math.min(Math.max(ov.streak_days || 0, 0), 21);
      const pct = Math.round(day / 21 * 100);
      // 本次计划量：合并二轮用后端只读预览的真实张数；其它词库沿用配额公式。
      const _merged = due.merged_round2 && due.merged_round2.active ? due.merged_round2 : null;
      const _mSel = !!(_merged && (_merged.decks || []).includes(deck));
      const _scoped = _mSel
        ? (_merged.decks || []).map((k) => (due.decks || []).find((x) => x.key === k)).filter(Boolean)
        : (due.decks || []).filter((x) => x.key === deck);
      const _due = _scoped.reduce((s, x) => s + (x.due || 0), 0);
      const _mp = _mSel && _merged.preview ? _merged.preview : null;
      let _nNew = 0, _nRev = 0;
      if (_mp && typeof _mp.card_count === "number") {
        _nNew = Math.max(0, _mp.new_count || 0);
        _nRev = Math.max(0, _mp.card_count - _nNew);
      } else {
        const _dk = _scoped[0] || (due.decks || []).find((x) => x.key === deck);
        _nNew = _dk ? Math.min(_dk.new, _dk.new_daily || 5) : 0;
        const _tt = _dk ? ((_dk.key === "zhuanshengben") ? 50 : ((_dk.new_daily || 5) + (_dk.review_daily || 12))) : 0;
        _nRev = _dk ? Math.max(0, _tt - _nNew) : 0;
      }
      card.innerHTML =
        '<div class="card-title">' + icon("calendar", 16) + "21 天记忆计划</div>"
        + '<div style="display:flex;align-items:baseline;gap:7px">'
        + '<b class="mono" style="font-size:26px;font-weight:600;letter-spacing:-.02em">' + day + '</b>'
        + '<span class="fs12" style="color:var(--faint)">/ 21 天' + (day >= 21 ? " · 已达成" : "") + '</span></div>'
        + '<div class="pbar" style="margin-top:10px"><div style="width:' + pct + '%"></div></div>'
        + '<div class="d21-meta">' + icon("target", 12)
        + ' 今日到期 ' + _due + ' · 本轮 ' + (_nRev + _nNew) + ' 张 · 连续 ' + (ov.streak_days || 0) + ' 天</div>';
    }).catch(function () { const card = $("day21Card"); if (card) card.innerHTML = ""; });
  }
  /* ---------- 每日计划：晨新词 → 白天复习 → 睡前顽固词 → 次日晨复盘 ---------- */
  function loadRhythm() {
    const card = $("rhythmCard");
    if (!card) return;
    apiGet("/api/rhythm/today?deck=" + encodeURIComponent(deck)).then((d) => {
      if (!d || !d.stages) return;
      const stageIcons = { morning_new: "sun", daytime_review: "target", bedtime: "moon", morning_recap: "calendar" };
      const stages = d.stages.map((s) =>
        '<div class="rhythm-stage' + (s.done ? " done" : "") + '">'
        + '<span class="rhythm-ic">' + icon(stageIcons[s.key] || "compass", 16) + "</span>"
        + '<div class="rhythm-body"><div class="rhythm-t">' + esc(s.label)
        + (s.done ? ' <span class="pill green" style="padding:0 6px;font-size:10px">完成</span>' : "")
        + "</div><div class=\"rhythm-s\">" + esc(s.desc) + "</div></div>"
        + '<span class="rhythm-c">' + (s.done ? icon("check", 15) : s.count) + "</span>"
        + "</div>").join("");
      const bedDone = !!(d.stages || []).find(s => s.key === "bedtime" && s.done);
      const momDone = !!(d.stages || []).find(s => s.key === "morning_recap" && s.done);
      let actionBtns = "";
      const hour = new Date().getHours();
      const isMorning = hour <= 12;   // 0-12点 晨单词, 13-23点 睡前单词(2026-09 用户拍板: 分时间显示)
      if (isMorning) {
        if (d.morning_words && d.morning_words.length && !momDone) {
          actionBtns += '<button class="btn btn-ghost" id="rhythmMornBtn">' + icon("sun", 14) + "晨单词 · 过一遍顽固词（" + d.morning_words.length + "）</button>";
        }
      } else {
        if (d.bedtime_words && d.bedtime_words.length && !bedDone) {
          const bedLabel = d.bedtime_kind === "due" ? "睡前巩固到期词" : "睡前清顽固词";
          actionBtns += '<button class="btn btn-night" id="rhythmBedBtn">' + icon("moon", 14) + bedLabel + "（" + d.bedtime_words.length + "）</button>";
        }
      }
      card.innerHTML = '<div class="card card-pad mt14">'
        + '<div class="card-title">' + icon("compass", 16) + "今日节奏" + "</div>"
        + '<div class="rhythm-track">' + stages + "</div>"
        + (actionBtns ? '<div class="btn-row mt12" style="justify-content:flex-start;gap:8px">' + actionBtns + "</div>" : "")
        + "</div>";
      const bb = $("rhythmBedBtn");
      if (bb) bb.onclick = () => startSession("bedtime");
      const mb = $("rhythmMornBtn");
      if (mb) mb.onclick = () => startSession("morning");
    }).catch(() => {});
  }

  /* ---------- 句子翻译(英译汉/汉译英，2026-10) ---------- */
  let trMode = "en2zh", trCards = [], trIdx = 0, trResults = [];
  let trReqId = "", trLastAns = "";   // 幂等：同一份答案重试复用 request_id，改答案才换新

  function renderTranslate() {
    mode = "translate";
    focusMode(true);
    document.body.classList.remove("study-studio-page");
    document.body.classList.add("study-focus-page");
    apiGet("/api/translate/stats").then((st) => {
      const done = (st && st.total) || 0;
      const mis = (st && st.mistakes) || 0;
      const _sv = trLoadBatch();
      const _resume = _sv
        ? '<div class="card card-pad mt14"><div class="flex-between wrap" style="gap:10px">'
          + '<span class="fs13 dim">上次' + (_sv.mode === "en2zh" ? "英译汉" : "汉译英")
          + "还剩 <b style=\"color:var(--primary)\">" + (_sv.cards.length - _sv.idx) + "</b> / "
          + _sv.cards.length + " 句没做</span>"
          + '<button class="btn btn-primary" id="trResumeBtn">继续上次</button></div></div>'
        : "";
      app.innerHTML = '<div class="page-head"><h1>' + icon("type", 20) + " 句子翻译</h1>"
        + '<div class="sub">句子用词全在专升本词库内 · AI 按要点逐点精判 · 每次 5 句</div></div>'
        + _resume
        + '<div class="tr-modes">'
        + '<div class="card card-pad quick-card" id="trEn2zh" role="button" tabindex="0">'
        + '<span class="q-ic tone-blue">' + icon("type", 19) + '</span>'
        + '<span class="q-t">英译汉</span><span class="q-s">给英文句子 → 译成中文，练读懂与语感</span></div>'
        + '<div class="card card-pad quick-card" id="trZh2en" role="button" tabindex="0">'
        + '<span class="q-ic tone-gold">' + icon("edit", 19) + '</span>'
        + '<span class="q-t">汉译英</span><span class="q-s">给中文句子（含英文提示）→ 译成英文，练产出</span></div>'
        + '</div>'
        + '<div class="card card-pad mt14"><div class="flex-between wrap" style="gap:8px">'
        + '<span class="fs13 dim">出题不重复 · 从易到难（入门 → 进阶 → 冲刺）</span>'
        + '<span class="fs13 dim">已练 <b style="color:var(--primary)">' + done + '</b> 句'
        + (mis ? ' · 错题本里 <b style="color:var(--warn)">' + mis + '</b> 句' : '') + '</span>'
        + '</div>'
        + (mis ? '<button class="btn btn-ghost mt12" id="trMistakes" style="width:100%">'
            + icon("alert", 15) + " 查看错句错题本（" + mis + " 句）</button>" : "")
        + '<button class="btn btn-ghost mt8" id="trHistory" style="width:100%">'
        + icon("type", 15) + " 答题记录</button>"
        + '</div>';
      $("trEn2zh").onclick = () => pickTranslate("en2zh");
      $("trZh2en").onclick = () => pickTranslate("zh2en");
      const _rb = $("trResumeBtn"); if (_rb) _rb.onclick = () => trResume();
      const _tm = $("trMistakes"); if (_tm) _tm.onclick = () => showMistakes();
      const _th = $("trHistory"); if (_th) _th.onclick = () => renderTrHistory();
    }).catch((e) => toast(e.message, "err"));
  }

  /* ---- 答题记录: 统计概览 + 筛选 + 增强记录卡(含参考译文) ---- */
  var _trH = { items: [], stats: {}, filter: "all", limit: 20 };
  var _TRH_TABS = [["all", "全部"], ["wrong", "只看错误"], ["en2zh", "英译汉"], ["zh2en", "汉译英"]];
  var _TRH_V = { correct: ["正确", "green"], partial: ["基本正确", "gold"],
                 wrong: ["错误", "red"], unknown: ["自评", "faint"] };
  var _TRH_T = { easy: "易", mid: "中", hard: "难" };

  function _trHW(ts) {
    // "2026-10-14T00:26:53" → 今天 "今天 00:26" / 更早 "10/13 21:40"
    var t = String(ts || "").replace("T", " ");
    if (t.length < 16) return t;
    var d = new Date();
    var p = function (n) { return (n < 10 ? "0" : "") + n; };
    var today = d.getFullYear() + "-" + p(d.getMonth() + 1) + "-" + p(d.getDate());
    return (t.slice(0, 10) === today ? "今天 " : t.slice(5, 10).replace("-", "/") + " ") + t.slice(11, 16);
  }

  function renderTrHistory() {
    mode = "translate"; focusMode(true);
    document.body.classList.remove("study-studio-page");
    document.body.classList.add("study-focus-page");
    app.innerHTML = '<div class="page-head"><div class="flex-between"><h1>' + icon("clipboard", 20)
      + ' 翻译答题记录</h1><button class="btn btn-ghost" id="thBack">' + icon("chevL", 14)
      + ' 返回</button></div><div class="sub">读取中…</div></div>';
    $("thBack").onclick = function () { renderTranslate(); };
    apiGet("/api/translate/history?limit=500").then(function (d) {
      _trH.items = (d && d.items) || [];
      _trH.stats = (d && d.stats) || {};
      _trH.filter = "all"; _trH.limit = 20;
      _trHDraw();
    }).catch(function (e) { toast(e.message, "err"); });
  }

  function _trHDraw() {
    var st = _trH.stats || {}, total = st.total || 0;
    var okN = st.correct || 0, pN = st.partial || 0, wN = st.wrong || 0;
    var rate = total ? Math.round(okN / total * 100) : 0;
    var items = _trH.items;

    var cards = [
      ["clipboard", total, "累计作答", "每次作答一条（重练也计入）"],
      ["trending", rate + "%", "正确率", "正确 " + okN + " · 基本正确 " + pN + " · 错误 " + wN],
      ["sun", st.today || 0, "今日作答", "今天 0 点起"],
      ["repeat", st.mistakes || 0, "待重练", "错题本 · 最新状态（非累计）"]
    ].map(function (c) {
      return '<div class="card stat"><div class="s-ic">' + icon(c[0], 22) + "</div><div>"
        + '<div class="s-num">' + c[1] + '</div><div class="s-label">' + c[2]
        + '</div><div class="s-sub">' + c[3] + "</div></div></div>";
    }).join("");

    function nOf(f) {
      if (f === "all") return items.length;
      if (f === "wrong") return items.filter(function (h) { return h.verdict === "wrong"; }).length;
      return items.filter(function (h) { return h.mode === f; }).length;
    }
    var tabs = _TRH_TABS.map(function (t) {
      return '<button class="tab' + (_trH.filter === t[0] ? " active" : "") + '" data-f="' + t[0] + '">'
        + t[1] + '<span class="trh-n">' + nOf(t[0]) + "</span></button>";
    }).join("");

    var list = items.filter(function (h) {
      var f = _trH.filter;
      if (f === "all") return true;
      if (f === "wrong") return h.verdict === "wrong";
      return h.mode === f;
    });

    var rows = list.slice(0, _trH.limit).map(function (h) {
      var v = _TRH_V[h.verdict] || _TRH_V.unknown;
      var dir = h.mode === "zh2en" ? "汉译英" : "英译汉";
      var src = h.mode === "zh2en" ? h.zh : h.en;
      var ref = h.reference || (h.mode === "zh2en" ? h.en : h.zh);
      var bad = h.verdict === "wrong";
      var ana = h.analysis || [];
      var tags = (h.tense || h.pattern || h.cause)
        ? '<div class="tr-tags">'
          + (h.tense ? '<span class="tr-tag">时态 · ' + esc(h.tense) + "</span>" : "")
          + (h.pattern ? '<span class="tr-tag alt">句型 · ' + esc(h.pattern) + "</span>" : "")
          + (h.cause ? '<span class="tr-tag bad">错因 · ' + esc(h.cause) + "</span>" : "")
          + "</div>"
        : "";
      var anaBox = ana.length
        ? '<div class="tr-analysis"><div class="tr-ana-t">' + icon("book", 14) + " 详细解析</div>"
          + ana.map(function (a) {
              return '<div class="tr-ana-row"><b>' + esc(a.h) + "</b><span>" + esc(a.b) + "</span></div>";
            }).join("") + "</div>"
        : '<button class="btn btn-ghost trh-gen" data-log="' + h.id + '">'
          + icon("sparkles", 14) + " 生成详细解析</button>";
      return '<div class="card card-pad trh-item">'
        + '<div class="trh-head">'
        + '<span class="pill ' + v[1] + '">' + icon(bad ? "x" : "check", 12) + v[0] + "</span>"
        + '<span class="pill faint mini">' + dir + "</span>"
        + (h.phrase ? '<span class="pill gold mini">' + esc(h.phrase) + "</span>" : "")
        + (h.level ? '<span class="pill faint mini">' + (_TRH_T[h.level] || h.level) + "</span>" : "")
        + '<span class="trh-w">' + esc(_trHW(h.ts)) + "</span></div>"
        + '<div class="trh-src">' + esc(src) + "</div>"
        + '<div class="trh-ans' + (bad ? " bad" : "") + '"><b>你译</b><span>' + (esc(h.answer) || "—") + "</span></div>"
        + (bad && ref ? '<div class="trh-ref"><b>参考</b><span>' + esc(ref) + "</span></div>" : "")
        + grammarTagsHtml(h) + tags + anaBox
        + (h.comment ? '<div class="trh-cmt">' + esc(h.comment) + "</div>" : "")
        + "</div>";
    }).join("");

    var more = list.length > _trH.limit
      ? '<button class="btn btn-ghost mt14" id="trhMore" style="width:100%">还有 '
        + (list.length - _trH.limit) + " 条 · 加载更多</button>"
      : "";

    var body = list.length ? '<div id="trhList">' + rows + more + "</div>"
      : '<div class="empty">' + icon("clipboard", 46) + '<div class="e-title">'
        + (_trH.filter === "all" ? "还没有答题记录" : "这个筛选下没有记录")
        + '</div><div class="e-sub">' + (_trH.filter === "all"
          ? "去练一组翻译，每次作答都会逐条留档" : "换个筛选看看")
        + "</div></div>";

    app.innerHTML = '<div class="page-head"><div class="flex-between"><h1>' + icon("clipboard", 20)
      + ' 翻译答题记录</h1><button class="btn btn-ghost" id="thBack">' + icon("chevL", 14)
      + ' 返回</button></div><div class="sub">逐条留档 · 含你译 / 判定 / 参考译文 / 错因'
      + (total ? " · 共 " + total + " 条" : "") + "</div></div>"
      + '<div class="trh-stats" style="margin-bottom:14px">' + cards + "</div>"
      + '<div class="tabs" id="trhTabs">' + tabs + "</div>"
      + '<div style="margin-top:14px">' + body + "</div>";

    $("thBack").onclick = function () { renderTranslate(); };
    $("trhTabs").onclick = function (ev) {
      var b = ev.target.closest("button[data-f]");
      if (!b) return;
      _trH.filter = b.getAttribute("data-f");
      _trH.limit = 20;
      _trHDraw();
    };
    var mb = $("trhMore");
    if (mb) mb.onclick = function () { _trH.limit += 20; _trHDraw(); };
    var lw = $("trhList");
    if (lw) lw.onclick = function (ev) {
      var g = ev.target.closest("button[data-log]");
      if (!g) return;
      _trHGen(parseInt(g.getAttribute("data-log"), 10), g);
    };
  }

  /* 给历史记录补生成解析(老库无解析时); 生成后写回并就地更新, 不新增记录 */
  function _trHGen(id, btn) {
    if (!btn || btn.disabled) return;
    btn.disabled = true;
    btn.innerHTML = icon("refresh", 14) + " 生成中…";
    apiPost("/api/translate/analysis", { log_id: id }).then(function (r) {
      if (r && r.error) { toast(r.error, "err"); return; }
      var it = null;
      for (var i = 0; i < _trH.items.length; i++) if (_trH.items[i].id === id) it = _trH.items[i];
      if (it) {
        it.analysis = (r && r.analysis) || [];
        it.tense = (r && r.tense) || "";
        it.pattern = (r && r.pattern) || "";
        it.comment = (r && r.comment) || "";
      }
      _trHDraw();
      toast((r && r.analysis && r.analysis.length) ? "解析生成完成" : "AI 暂时连不上，稍后再试", "ok");
    }).catch(function (e) {
      btn.disabled = false;
      btn.innerHTML = icon("sparkles", 14) + " 生成详细解析";
      toast((e && e.message) || "生成失败", "err");
    });
  }

  function showMistakes() {
    mode = "translate"; focusMode(true);
    document.body.classList.remove("study-studio-page");
    document.body.classList.add("study-focus-page");
    apiGet("/api/translate/mistakes").then((d) => {
      const items = (d && d.items) || [];
      if (!items.length) { toast("错题本是空的，继续保持", "ok"); renderTranslate(); return; }
      const rows = items.map((m, i) => {
        const dir = m.mode === "zh2en" ? "汉译英" : "英译汉";
        const src = m.mode === "zh2en" ? m.zh : m.en;
        const refLabel = m.mode === "zh2en" ? "参考英文" : "参考译文";
        const ref = m.mode === "zh2en" ? m.en : m.zh;
        const hasAna = Array.isArray(m.analysis) && m.analysis.length > 0;
        return '<div class="card card-pad mt12 mk-item" role="button" tabindex="0" data-idx="' + i + '" style="cursor:pointer">'
          + '<div class="flex-between wrap" style="gap:6px">'
          + '<span class="pill">' + dir + "</span>"
          + (m.phrase ? '<span class="pill gold">' + esc(m.phrase) + "</span>" : "")
          + (m.cause ? '<span class="pill red">错因·' + esc(m.cause) + "</span>" : "")
          + '<span class="fs11 dim">复习 ' + (m.step + 1) + "/4 · 下次 " + esc(m.due_date || "") + "</span></div>"
          + '<div class="tr-prompt mt10">' + esc(src) + "</div>"
          + '<div class="tr-ref mt10"><b>' + refLabel + "</b><span>" + esc(ref) + "</span></div>"
          + '<div class="flex-between mt10" style="gap:8px;align-items:center">'
          + '<span class="fs12 dim">' + icon("sparkles", 13) + (hasAna ? " 查看之前的 AI 解析" : " 点击查看 / 补生成 AI 解析") + "</span>"
          + '<span class="fs12" style="color:var(--accent);font-weight:700">点击查看 ' + icon("arrowR", 13) + "</span></div></div>";
      }).join("");
      app.innerHTML = '<div class="page-head"><div class="flex-between"><h1>'
        + icon("alert", 20) + " 翻译错题本</h1>"
        + '<button class="btn btn-ghost" id="mkBack">' + icon("chevL", 14) + " 返回</button></div>"
        + '<div class="sub">待重练 ' + items.length + " 句 · 点击任意错题查看之前的 AI 解析</div></div>"
        + '<div id="mkList">' + rows + "</div>";
      $("mkBack").onclick = () => renderTranslate();
      const listEl = $("mkList");
      if (listEl) {
        listEl.onclick = (ev) => {
          const c = ev.target.closest(".mk-item");
          if (!c) return;
          const m = items[parseInt(c.getAttribute("data-idx"), 10)];
          if (m) showMistakeDetail(m);
        };
        listEl.onkeydown = (ev) => {
          if (ev.key !== "Enter" && ev.key !== " ") return;
          const c = ev.target.closest(".mk-item");
          if (!c) return;
          ev.preventDefault();
          const m = items[parseInt(c.getAttribute("data-idx"), 10)];
          if (m) showMistakeDetail(m);
        };
      }
    }).catch((e) => toast(e.message, "err"));
  }

  function showMistakeDetail(m) {
    mode = "translate"; focusMode(true);
    document.body.classList.remove("study-studio-page");
    document.body.classList.add("study-focus-page");
    const dir = m.mode === "zh2en" ? "汉译英" : "英译汉";
    const src = m.mode === "zh2en" ? m.zh : m.en;
    const refLabel = m.mode === "zh2en" ? "参考英文" : "参考译文";
    const ref = m.mode === "zh2en" ? m.en : m.zh;
    const verdict = m.log_verdict || m.verdict || "unknown";
    const v = _TRH_V[verdict] || _TRH_V.unknown;
    const bad = verdict === "wrong";
    const ana = Array.isArray(m.analysis) ? m.analysis : [];
    const myAns = m.log_answer || m.answer || "";
    const when = m.log_ts || m.ts || "";
    const anaBox = ana.length
      ? '<div class="tr-analysis"><div class="tr-ana-t">' + icon("book", 14) + " 之前的 AI 解析"
        + (when ? ' <span class="fs11 faint" style="font-weight:500">· ' + esc(_trHW(when)) + "</span>" : "")
        + "</div>" + ana.map(function (a) {
          return '<div class="tr-ana-row"><b>' + esc(a.h) + "</b><span>" + esc(a.b) + "</span></div>";
        }).join("") + "</div>"
      : (m.log_id
        ? '<div class="card mt12" style="padding:14px"><div class="fs13 dim">这条错题还没有保存 AI 解析，可以现场补生成（不会改动复习进度）。</div>'
          + '<button class="btn btn-ghost mt10" id="mkGen">' + icon("sparkles", 14) + " 生成详细解析</button></div>"
        : '<div class="card mt12" style="padding:14px"><div class="fs13 dim">这条旧错题没有对应的 AI 解析记录。</div></div>');
    app.innerHTML = '<div class="page-head"><div class="flex-between"><h1>'
      + icon("clipboard", 20) + " 错题解析详情</h1>"
      + '<button class="btn btn-ghost" id="mkDetailBack">' + icon("chevL", 14) + " 返回错题本</button></div>"
      + '<div class="sub">' + dir + " · 复习 " + (m.step + 1) + "/4 · 下次 " + esc(m.due_date || "") + "</div></div>"
      + '<div class="card card-pad">'
      + '<div class="flex-between wrap" style="gap:6px">'
      + '<span class="pill ' + v[1] + '">' + icon(bad ? "x" : "check", 12) + v[0] + "</span>"
      + (m.phrase ? '<span class="pill gold">' + esc(m.phrase) + "</span>" : "")
      + (m.cause ? '<span class="pill red">错因·' + esc(m.cause) + "</span>" : "")
      + "</div>"
      + '<div class="tr-prompt mt10">' + esc(src) + "</div>"
      + '<div class="trh-ans' + (bad ? " bad" : "") + ' mt10"><b>你译</b><span>' + (esc(myAns) || "—") + "</span></div>"
      + '<div class="tr-ref mt10"><b>' + refLabel + "</b><span>" + esc(ref) + "</span></div>"
      + grammarTagsHtml(m)
      + ((m.pattern) ? '<div class="tr-tags">'
        + '<span class="tr-tag alt">句型 · ' + esc(m.pattern) + "</span>"
        + "</div>" : "")
      + anaBox
      + (m.comment ? '<div class="trh-cmt mt12">' + esc(m.comment) + "</div>" : "")
      + '<div class="btn-row mt14"><button class="btn btn-ghost" id="mkDetailBack2">' + icon("chevL", 14) + " 返回错题本</button></div>"
      + "</div>";
    const back = () => showMistakes();
    $("mkDetailBack").onclick = back;
    $("mkDetailBack2").onclick = back;
    const gen = $("mkGen");
    if (gen) gen.onclick = function () {
      if (gen.disabled) return;
      gen.disabled = true;
      gen.innerHTML = icon("refresh", 14) + " 生成中…";
      apiPost("/api/translate/analysis", { log_id: m.log_id }).then(function (r) {
        if (r && r.error) { toast(r.error, "err"); gen.disabled = false; gen.innerHTML = icon("sparkles", 14) + " 生成详细解析"; return; }
        m.analysis = (r && r.analysis) || [];
        m.tense = (r && r.tense) || m.tense || "";
        m.pattern = (r && r.pattern) || m.pattern || "";
        m.comment = (r && r.comment) || m.comment || "";
        showMistakeDetail(m);
        toast((r && r.analysis && r.analysis.length) ? "解析生成完成" : "AI 暂时连不上，稍后再试", "ok");
      }).catch(function (e) {
        gen.disabled = false;
        gen.innerHTML = icon("sparkles", 14) + " 生成详细解析";
        toast((e && e.message) || "生成失败", "err");
      });
    };
  }

  /* ---- 翻译进度存档（2026-11-25 用户要求：退出后进度不丢，24h 内可续） ----
     只存 localStorage，不落库；记录本批 5 句的题目、进行到第几句、已判结果 */
  var TR_SAVE = "tr_batch";
  function trSaveBatch(nextIdx) {
    try {
      if (!trCards || !trCards.length) return;
      var i = (typeof nextIdx === "number") ? nextIdx : trIdx;
      if (i >= trCards.length) { store.set(TR_SAVE, ""); return; }
      store.set(TR_SAVE, JSON.stringify({
        v: 1, ts: Date.now(), mode: trMode, idx: i, cards: trCards, results: trResults,
      }));
    } catch (e) { /* 隐私模式下 localStorage 不可用则静默 */ }
  }
  function trLoadBatch() {
    try {
      var raw = store.get(TR_SAVE, "");
      if (!raw) return null;
      var s = JSON.parse(raw);
      if (!s || s.v !== 1 || !Array.isArray(s.cards) || !s.cards.length) return null;
      if (!s.idx || s.idx >= s.cards.length) return null;         // 已做完的存档无效
      if (Date.now() - (s.ts || 0) > 24 * 3600 * 1000) return null; // 超 24h 作废
      return s;
    } catch (e) { return null; }
  }
  function trClearBatch() { store.set(TR_SAVE, ""); }
  function trHydrateCards(then) {
    /* 旧存档没有 note_targets：实时补全语法标签和 Obsidian 精确知识点目标 */
    const need = (trCards || []).filter((c) => c && c.id != null
      && (!Array.isArray(c.note_targets) || !c.note_targets.length)).map((c) => c.id);
    if (!need.length) { then(); return; }
    apiGet("/api/translate/meta?ids=" + need.join(",")).then((d) => {
      const items = (d && d.items) || {};
      (trCards || []).forEach((c) => {
        const x = items[String(c.id)];
        if (!x) return;
        if (!c.grammar) c.grammar = x.grammar || "";
        if (!c.tense) c.tense = x.tense || "";
        if (!c.point) c.point = x.point || "";
        c.notes = x.notes || c.notes;
        c.note_targets = x.note_targets || c.note_targets;
      });
      trSaveBatch();
      then();
    }).catch(() => then());
  }
  function trResume() {
    var s = trLoadBatch();
    if (!s) { renderTranslate(); return; }
    trMode = s.mode || "en2zh";
    trCards = s.cards;
    trIdx = s.idx;
    trResults = s.results || [];
    trReqId = ""; trLastAns = "";
    mode = "translate"; focusMode(true);
    document.body.classList.remove("study-studio-page");
    document.body.classList.add("study-focus-page");
    trHydrateCards(renderTrCard);
  }

  /* 点「英译汉 / 汉译英」：上次同模式还有没做完的句子 → 先问一句，避免误清进度 */
  function pickTranslate(m) {
    const sv = trLoadBatch();
    if (sv && sv.mode === m) {
      const left = sv.cards.length - sv.idx;
      const name = m === "en2zh" ? "英译汉" : "汉译英";
      if (window.confirm("上次" + name + "还有 " + left + " 句没做完。\n\n确定：接着上次做\n取消：重新开一批")) {
        trResume();
        return;
      }
    }
    startTranslate(m);
  }

  function startTranslate(m) {
    trClearBatch();          // 主动重新开始 → 丢掉上次未完成的存档
    trMode = m; trIdx = 0; trResults = []; trReqId = ""; trLastAns = "";
    mode = "translate"; focusMode(true);
    document.body.classList.remove("study-studio-page");
    document.body.classList.add("study-focus-page");
    app.innerHTML = '<div class="page-head"><h1>' + icon("type", 20) + " 句子翻译</h1></div>"
      + '<div id="trBody"><div class="sk" style="height:220px"></div></div>';
    apiGet("/api/translate/session?mode=" + m).then((d) => {
      if (!d || !(d.sentences || []).length) { toast("句库还没生成好，稍后再试", "err"); renderEntry(); return; }
      trCards = d.sentences;
      renderTrCard();
    }).catch((e) => { toast(e.message, "err"); renderEntry(); });
  }

  const OBS_VAULT = "学无止境";

  function obsNoteUri(file, heading) {
    let p = "专升本英语/" + String(file || "").replace(/\.md$/, "");
    if (heading) p += "#" + heading;
    return "obsidian://open?vault=" + encodeURIComponent(OBS_VAULT)
      + "&file=" + encodeURIComponent(p);
  }

  function noteHeadingShort(h) {
    return String(h || "").replace(/^([一二三四五六七八九十]+、|\d+\.(?!\d)\s*)/, "").trim();
  }

  /* 句子翻译：把本题语法点拆成标签，并给出对应 Obsidian 笔记（点击直接打开到具体知识点） */
  function grammarTagsHtml(c) {
    c = c || {};
    const parts = String(c.point || "").split(/[，,；;、]+/).map((s) => s.trim()).filter(Boolean);
    const seen = new Set();
    let tags = "";
    const addTag = (label, txt) => {
      const k = label + "|" + txt;
      if (!txt || seen.has(k)) return;
      seen.add(k);
      tags += '<span class="tr-tag">' + esc(label) + " · " + esc(txt) + "</span>";
    };
    addTag("句型", c.grammar || "");
    addTag("时态", c.tense || "");
    parts.forEach((p) => addTag("语法点", p));
    const targets = (c.note_targets && c.note_targets.length)
      ? c.note_targets
      : (c.notes || []).map((n) => (typeof n === "string" ? { file: n, heading: "" } : n));
    targets.forEach((t) => {
      const f = t && typeof t === "object" ? (t.file || t.title || "") : String(t || "");
      const h = t && typeof t === "object" ? (t.heading || "") : "";
      if (!f) return;
      const shortH = noteHeadingShort(h);
      const label = f + (shortH ? " · " + shortH : "");
      tags += '<a class="tr-tag alt tr-note-link" style="text-decoration:none" href="'
        + esc(obsNoteUri(f, h)) + '" title="在 Obsidian 打开：' + esc(f + (h ? "#" + h : "")) + '">'
        + icon("book", 12) + " " + esc(label) + "</a>";
    });
    return tags ? '<div class="tr-tags tr-grammar-tags">' + tags + "</div>" : "";
  }

  function renderTrCard() {
    if (trIdx >= trCards.length) { finishTranslate(); return; }
    const c = trCards[trIdx];
    const isEn = trMode === "en2zh";
    const lvMap = { easy: "入门", mid: "进阶", hard: "冲刺" };
    const words = (c.words || []).map((w) => '<span class="chip mini tr-wd" role="button" tabindex="0" data-w="'
      + esc(w) + '" title="点击看释义">' + esc(w) + "</span>").join("");
    app.innerHTML = '<div class="page-head"><h1>' + icon("type", 20) + " " + (isEn ? "英译汉" : "汉译英")
        + " · " + (trIdx + 1) + " / " + trCards.length + "</h1>"
      + '<div class="sub">' + (lvMap[c.level] || "") + " 难度 · " + (isEn ? "把英文译成中文" : "把中文译成英文")
      + (c.review ? ' · <b style="color:var(--warn)">错句重练</b>' : "") + "</div></div>"
      + '<div class="card card-pad">'
      + '<div class="tr-prompt">' + esc(c.prompt) + "</div>"
      + grammarTagsHtml(c)
      + (!isEn && c.skeleton
        ? '<button class="btn btn-ghost mini mt8" id="skelToggle">' + icon("eye", 13)
          + " 卡住了？看首字母提示</button>"
          + '<div class="tr-hint hidden mt8" id="skelBox">' + esc(c.skeleton) + "</div>"
        : "")
      + (c.phrase ? '<div class="tr-words">本句固定搭配：<span class="chip mini tr-ph" role="button" tabindex="0" data-ph="'
          + esc(c.phrase) + '" data-cn="' + esc(c.phrase_cn || "") + '">' + esc(c.phrase) + "</span></div>" : "")
      + (words ? '<div class="tr-words">本句词库词：' + words + "</div>" : "")
      + '<textarea class="tr-input" id="trInput" rows="3" placeholder="' + (isEn ? "写出你的中文翻译…" : "写出你的英文翻译…") + '"></textarea>'
      + '<div class="btn-row mt12"><button class="btn btn-primary btn-lg" id="trSubmit">' + icon("check", 16) + " 提交判定</button>"
      + '<button class="btn btn-ghost" id="trQuit">退出</button></div></div>';
    $("trQuit").onclick = () => {
      trSaveBatch();
      toast("进度已保留，下次点「继续上次」接着做", "ok");
      renderEntry();
    };
    $("trSubmit").onclick = () => submitTranslate(c);
    const skBtn = $("skelToggle");
    if (skBtn) skBtn.onclick = () => {
      const box = $("skelBox");
      if (!box) return;
      const hidden = box.classList.toggle("hidden");
      skBtn.innerHTML = icon("eye", 13) + (hidden ? " 卡住了？看首字母提示" : " 收起首字母提示");
    };
    const phEl = document.querySelector(".tr-ph");
    if (phEl) phEl.onclick = () => showPhrase(phEl);
    // 单词 chip 可点：弹出释义（2026-11-25 用户要求「不会的时候可以看看」）
    document.querySelectorAll(".tr-wd").forEach((el) => {
      el.onclick = (e) => { e.stopPropagation(); showWord(el); };
      el.onkeydown = (e) => {
        if (e.key === "Enter" || e.key === " ") { e.preventDefault(); showWord(el); }
      };
    });
    trSaveBatch();           // 进入某句即存档（中途关页面也能续上）
    const ta = $("trInput"); if (ta) ta.focus();
  }

  /* 点短语 → 弹出中文意思（2026-10 用户要求；2026-11-25 改为查库补全释义） */
  function showPhrase(el) {
    let box = $("trPhBox");
    if (box) box.remove();
    const ph = el.getAttribute("data-ph") || "";
    const cn = el.getAttribute("data-cn") || "";
    box = document.createElement("div");
    box.id = "trPhBox";
    box.className = "tr-phbox tr-wdbox";
    box.innerHTML = "<b>" + esc(ph) + "</b>"
      + (cn ? "<span>" + esc(cn) + "</span>" : "<span class='dim'>查询中…</span>");
    document.body.appendChild(box);
    positionBox(box, el);
    if (!cn) {
      apiGet("/api/phrases/lookup?phrase=" + encodeURIComponent(ph)).then((d) => {
        if (!box.isConnected) return;
        if (!d || !d.found) {
          box.innerHTML = "<b>" + esc(ph) + "</b><span class='dim'>词库暂无这条搭配的释义</span>";
        } else {
          const ex = (d.examples || [])[0] || {};
          box.innerHTML = "<b>" + esc(d.phrase) + "</b>"
            + "<span>" + esc(d.meaning || "") + "</span>"
            + (d.cat ? "<span class='dim tr-wd-f'>" + esc(d.cat) + "</span>" : "")
            + (ex.en ? "<em class='tr-wd-ex'>" + esc(ex.en) + "</em>" : "")
            + (ex.cn ? "<em class='tr-wd-cn'>" + esc(ex.cn) + "</em>" : "");
        }
        positionBox(box, el);
      }).catch(() => {
        if (box.isConnected) {
          box.innerHTML = "<b>" + esc(ph) + "</b><span class='dim'>查询失败，稍后再试</span>";
        }
      });
    }
    const off = (ev) => {
      if (box && !box.contains(ev.target)) { box.remove(); document.removeEventListener("click", off); }
    };
    setTimeout(() => document.addEventListener("click", off), 0);
  }

  /* 弹窗定位（短语/单词弹窗共用，2026-11-25）
     优先显示在触发元素「上方」——翻译页输入框在下，弹窗挡输入框会看不全 */
  function positionBox(box, el) {
    const r = el.getBoundingClientRect();
    const w = box.offsetWidth || 220;
    const h = box.offsetHeight || 120;
    const spaceAbove = r.top - 8;
    const top = (spaceAbove >= h + 8)
      ? r.top - h - 8
      : Math.min(r.bottom + 8, window.innerHeight - h - 8);
    box.style.left = Math.max(8, Math.min(r.left, window.innerWidth - w - 8)) + "px";
    box.style.top = Math.max(8, top) + "px";
  }

  /* 点翻译页单词 → 弹出释义（音标 / 中文义 / 例句 / 真题频次）
     2026-11-25 用户要求：不会的时候可以看看，不打断答题 */
  function showWord(el) {
    const old = document.getElementById("trWdBox");
    if (old) old.remove();
    const w = el.getAttribute("data-w") || "";
    const box = document.createElement("div");
    box.id = "trWdBox";
    box.className = "tr-phbox tr-wdbox";
    box.innerHTML = "<b>" + esc(w) + "</b><span class='dim'>查询中…</span>";
    document.body.appendChild(box);
    positionBox(box, el);
    apiGet("/api/words/lookup?word=" + encodeURIComponent(w)).then((d) => {
      if (!box.isConnected) return;
      if (!d || !d.found) {
        box.innerHTML = "<b>" + esc(w) + "</b><span class='dim'>词库暂无这个词</span>";
      } else {
        box.innerHTML = "<b>" + esc(d.word) + "</b>"
          + (d.phonetic ? "<i class='tr-wd-p'>/" + esc(d.phonetic) + "/</i>" : "")
          + "<span>" + esc(d.meaning || "") + "</span>"
          + (d.example ? "<em class='tr-wd-ex'>" + esc(d.example) + "</em>" : "")
          + (d.example_cn ? "<em class='tr-wd-cn'>" + esc(d.example_cn) + "</em>" : "")
          + (d.exam_freq ? "<span class='dim tr-wd-f'>真题出现 " + d.exam_freq + " 次</span>" : "");
      }
      positionBox(box, el);
    }).catch(() => {
      if (box.isConnected) {
        box.innerHTML = "<b>" + esc(w) + "</b><span class='dim'>查询失败，稍后再试</span>";
      }
    });
    const off = (ev) => {
      if (box && !box.contains(ev.target)) { box.remove(); document.removeEventListener("click", off); }
    };
    setTimeout(() => document.addEventListener("click", off), 0);
  }

  function submitTranslate(c) {
    const ans = ($("trInput").value || "").trim();
    if (!ans) { toast("先写出你的翻译再提交", "err"); return; }
    const btn = $("trSubmit");
    if (!btn || btn.disabled) return;          // 防重复点击（网络慢时连点也只提交一次）
    // 同一份答案重试复用 request_id；改了答案才生成新 id
    if (!trReqId || ans !== trLastAns) {
      trReqId = (window.crypto && crypto.randomUUID)
        ? crypto.randomUUID()
        : "tr-" + Date.now() + "-" + Math.random().toString(36).slice(2, 10);
      trLastAns = ans;
    }
    btn.disabled = true; btn.innerHTML = "AI 判定中…";
    apiPost("/api/translate/check", { sid: c.id, mode: trMode, answer: ans, request_id: trReqId }).then((r) => {
      if (!r || r.error) { toast((r && r.error) || "判定失败", "err"); btn.disabled = false; btn.innerHTML = icon("check", 16) + " 提交判定"; return; }
      if ((r.verdict || "unknown") === "unknown") {
        // 判不了 ≠ 错误：不记账、不排期，给用户「自己对照」再决定重试/跳过
        renderTrUnknown(c, ans, r || {});
        return;
      }
      trResults.push(r || {});
      trSaveBatch(trIdx + 1);   // 本句已判分 → 存档指向下一句，退出不重做
      renderTrFeedback(c, ans, r || {});
    }).catch((e) => {
      // 网络异常：保留用户输入与同一 request_id，允许安全重试
      toast(e.message, "err");
      btn.disabled = false; btn.innerHTML = icon("check", 16) + " 重试提交";
    });
  }

  /* AI 暂时判不了：内联「自己对照」步骤，而不是只弹 toast。
     这段不落库、不推进排期；重试复用同一 request_id，跳过只影响本次本地进度。 */
  function renderTrUnknown(c, ans, r) {
    const isEn = trMode === "en2zh";
    app.innerHTML = '<div class="page-head"><h1>' + icon("type", 20) + " " + (trIdx + 1) + " / " + trCards.length + " · 自己对照</h1></div>"
      + '<div class="card card-pad">'
      + grammarTagsHtml(c)
      + '<div class="ta-c"><div class="q-ic tone-blue" style="margin:0 auto">' + icon("bulb", 24) + "</div>"
      + '<div class="q-t mt8">AI 暂时判不了这道题</div>'
      + '<div class="q-s dim">先自己对照参考译文；这次不会计入成绩，也不会影响复习排期。</div></div>'
      + '<div class="tr-row mt14"><b>你的译文</b><span>' + esc(ans) + "</span></div>"
      + '<div class="tr-ref"><b>' + (isEn ? "题库参考译文" : "题库参考英文") + "</b><span>" + esc(r.reference || "") + "</span></div>"
      + '<div class="tr-row"><b>下一步</b><span>觉得还能改，点「重试判分」；暂时不想判，点「跳过这题」。</span></div>'
      + '<div class="btn-row mt14" style="justify-content:center">'
      + '<button class="btn btn-primary" id="trRetry">' + icon("refresh", 15) + " 重试判分</button>"
      + '<button class="btn btn-ghost" id="trSkip">' + icon("arrowR", 15) + " 跳过这题</button></div></div>";
    $("trRetry").onclick = () => {
      const btn = $("trRetry");
      btn.disabled = true; btn.innerHTML = "重新判分中…";
      apiPost("/api/translate/check", { sid: c.id, mode: trMode, answer: ans, request_id: trReqId }).then((res) => {
        if (!res || res.error) { toast((res && res.error) || "判定失败", "err"); btn.disabled = false; btn.innerHTML = icon("refresh", 15) + " 重试判分"; return; }
        if ((res.verdict || "unknown") === "unknown") { renderTrUnknown(c, ans, res || {}); return; }
        trResults.push(res || {});
        trSaveBatch(trIdx + 1);
        renderTrFeedback(c, ans, res || {});
      }).catch((e) => {
        toast(e.message, "err");
        btn.disabled = false; btn.innerHTML = icon("refresh", 15) + " 重试判分";
      });
    };
    $("trSkip").onclick = () => {
      trResults.push(r || {});
      trSaveBatch(trIdx + 1);
      trIdx += 1;
      renderTrCard();
    };
  }

  function renderTrFeedback(c, ans, r) {
    const v = r.verdict || "unknown";
    const M = { correct: { t: "正确", ic: "check", cls: "good" },
                partial: { t: "基本正确", ic: "alert", cls: "warn" },
                wrong: { t: "错误", ic: "x", cls: "bad" },
                unknown: { t: "暂不可判分（已保留你的答案，可重试）", ic: "bulb", cls: "dim" } }[v];
    const isEn = trMode === "en2zh";
    const pts = (r.points || []).map((p) =>
      '<div class="tr-point ' + (p.ok ? "ok" : "no") + '">' + icon(p.ok ? "check" : "x", 13) + " "
      + esc(p.point) + (p.why ? '<span class="tr-why">' + esc(p.why) + "</span>" : "") + "</div>").join("");
    app.innerHTML = '<div class="page-head"><h1>' + icon("type", 20) + " " + (trIdx + 1) + " / " + trCards.length + " · 判定</h1></div>"
      + '<div class="card card-pad">'
      + grammarTagsHtml(c)
      + '<div class="tr-verdict ' + M.cls + '">' + icon(M.ic, 22) + " " + M.t + "</div>"
      + ((r.tense || r.pattern || r.cause) ? '<div class="tr-tags">'
          + (r.tense ? '<span class="tr-tag">时态 · ' + esc(r.tense) + '</span>' : "")
          + (r.pattern ? '<span class="tr-tag alt">句型 · ' + esc(r.pattern) + '</span>' : "")
          + (r.cause ? '<span class="tr-tag bad">错因 · ' + esc(r.cause) + '</span>' : "")
          + '</div>' : "")
      + '<div class="tr-row"><b>' + (isEn ? "英文原文" : "中文原句") + "</b><span>" + esc(c.prompt) + "</span></div>"
      + '<div class="tr-row"><b>你的译文</b><span>' + esc(ans) + "</span></div>"
      + (pts ? '<div class="tr-points">' + pts + "</div>" : "")
      + (r.issues ? '<div class="tr-issues">' + icon("alert", 13) + " " + esc(r.issues) + "</div>" : "")
      + '<div class="tr-ref"><b>' + (isEn ? "题库参考译文" : "题库参考英文") + "</b><span>" + esc(r.reference || "") + "</span></div>"
      + (r.alt ? '<div class="tr-alt"><b>AI 补充译法（非题库答案，仅供参考）</b><span>' + esc(r.alt) + "</span></div>" : "")
      + (r.comment ? '<div class="tr-comment">' + icon("bulb", 13) + " " + esc(r.comment) + "</div>" : "")
      + ((r.analysis && r.analysis.length) ? '<div class="tr-analysis"><div class="tr-ana-t">' + icon("book", 14) + " 详细解析</div>"
          + r.analysis.map((a) => '<div class="tr-ana-row"><b>' + esc(a.h) + "</b><span>" + esc(a.b) + "</span></div>").join("")
          + "</div>" : "")
      + '<div class="btn-row mt14"><button class="btn btn-primary btn-lg" id="trNext">'
      + (trIdx + 1 >= trCards.length ? "看本次结果" : "下一句") + "</button></div></div>";
    $("trNext").onclick = () => { trIdx += 1; renderTrCard(); };
  }

  function finishTranslate() {
    trClearBatch();          // 一批做完 → 清掉存档
    const total = trResults.length;
    const ok = trResults.filter((r) => r.verdict === "correct").length;
    const part = trResults.filter((r) => r.verdict === "partial").length;
    const pct = total ? Math.round((ok / total) * 100) : 0;
    const tip = pct === 100 ? "全对！这组翻译拿下了"
      : pct >= 60 ? "不错，把错的句子回看一遍，记下错点"
      : "别急，翻译靠积累，错的句子进错题本多翻几遍";
    app.innerHTML = '<div class="card card-pad celebrate"><div class="cel-badge">' + icon("check", 34) + "</div>"
      + "<h2>本次翻译完成</h2>"
      + '<div class="fs15 mt8">正确 <b style="color:var(--ok-hi)">' + ok + "</b> · 基本正确 <b style=\"color:var(--warn)\">" + part + "</b> · 共 " + total + " 句</div>"
      + '<div class="fs13 dim mt8">' + tip + "</div>"
      + '<div class="btn-row mt20" style="justify-content:center">'
      + '<button class="btn btn-primary" id="trAgain">' + icon("refresh", 14) + " 再来一组</button>"
      + '<button class="btn btn-ghost" id="trBack">' + icon("home", 14) + " 回背单词</button></div></div>";
    $("trAgain").onclick = () => startTranslate(trMode);
    $("trBack").onclick = () => renderEntry();
  }

  function skeletonChips() { return '<span class="sk" style="height:32px;width:150px;display:inline-block"></span>'; }

  /* ---------- 开始会话 ---------- */
  async function startSession(m, newWords) {
    mode = m;
    weakWords = []; exIdx = 0;
    if (m === "battle") { renderBattle(); return; }   // 热血打字自己管理每关会话
    if (m === "spelling") { spellWrong = []; spellSlowOn = false; }
    if (m !== "spelling" && deck === "cartoon") { deck = "zhuanshengben"; store.set("deck", deck); toast("美漫生词不参与背单词，已切回核心词库", "gold"); } // 兼容旧数据: 历史 cartoon deck 已下线
    try {
      const body = { deck_key: deck, session_type: m };
      if (newWords) body.new_words = newWords;   // 自定义新词量（旧冲刺模式参数，保留兼容）
      const d = await apiPost("/api/sessions/start", body);
      if (!d.cards.length) { toast("这个词库暂时没有可学的卡", "err"); return; }
      session = d; cards = d.cards; idx = 0; allCards = null;
      if (m === "normal" || m === "micro") progressSave("study", { deck: deck, mode: m, idx: 0, total: cards.length });
      renderSession();
    } catch (e) { toast(e.message, "err"); }
  }

  /* ---------- 会话页 ---------- */
  function confirmExitStudy() {
    if (document.querySelector(".modal-mask")) return;
    const mask = document.createElement("div");
    mask.className = "modal-mask";
    mask.innerHTML = '<div class="modal" style="max-width:430px">'
      + '<div class="flex-between mb8"><b>退出学习？</b><button class="icon-btn" id="cdX" aria-label="关闭">' + icon("x", 14) + '</button></div>'
      + '<div class="fs13 dim" style="line-height:1.6">已答进度会保留，下次可继续。</div>'
      + '<div class="btn-row mt14" style="justify-content:flex-end;gap:8px">'
      + '<button class="btn btn-primary" data-a="resume">继续学习</button>'
      + '<button class="btn btn-ghost" data-a="exit">退出</button></div></div>';
    document.body.appendChild(mask);
    const close = (v) => {
      mask.remove();
      if (v === "exit") { toast("进度已保留，下次可继续", "ok"); renderEntry(); }
    };
    mask.querySelector("#cdX").onclick = () => close(null);
    mask.onclick = (e) => { if (e.target === mask) close(null); };
    mask.querySelectorAll("[data-a]").forEach((b) => { b.onclick = () => close(b.dataset.a); });
  }

  function renderSession() {
    if (mode === "battle") { renderBattle(); return; }
    if (session.session_type === "spelling") { renderSpellSession(); return; }
    focusMode(true);
    document.body.classList.remove("study-studio-page");
    document.body.classList.add("study-focus-page");
    document.body.classList.toggle("study-bedtime", mode === "bedtime" || !!(session && session.bedtime));
    document.body.classList.remove("study-studio-page");
    document.body.classList.add("study-focus-page");
    document.body.classList.toggle("study-bedtime", mode === "bedtime" || !!(session && session.bedtime));
    const _mergedSess = session.plan && session.plan.merged_round2;
    const _roundTxt = _mergedSess ? "二轮合并 · 中考 + 专升本核心"
      : (session.plan && session.plan.round === 2 ? "二轮巩固 · 先拼后翻" : "");
    app.innerHTML =
      '<div class="ss-study-head">'
      + '<div class="ss-sh-l"><span class="ss-sh-ico">' + icon("book", 18) + '</span><b>标准学习</b>'
      + '<span class="pill blue ss-mode-pill" id="ssModePill">' + (mode === "bedtime" ? "睡前巩固" : "新词学习") + '</span></div>'
      + '<div class="ss-sh-r"><span class="streak-flame" id="streakFlame">' + icon("flame", 17) + '<span class="num" id="streakNum">0</span></span>'
      + '<button class="btn btn-ghost ss-exit-btn" id="quitBtn">' + icon("chevL", 15) + "退出</button></div></div>"
      + '<div class="session-bar ss-progress-row">'
      + '<span class="ss-pb-mode" id="ssPbMode">' + (mode === "bedtime" ? "睡前巩固" : "新词学习") + '</span>'
      + '<div class="pbar grow"><div id="pFill" style="width:0%"></div></div>'
      + '<span class="fs12 dim mono ss-pb-count" id="pText"></span>'
      + '<span class="ss-pb-sel">标准学习</span></div>'
      + (session.carryover_count
        ? '<div class="fb-panel mb10" style="max-width:620px;margin:0 auto 10px">' + icon("rotate", 14)
          + " 已接上上次没背完的 <b>" + session.carryover_count + "</b> 个词，先把它们清掉。</div>"
        : "")
      + (session.plan.suggest_break
        ? '<div class="fb-panel mb14" style="max-width:620px;margin:0 auto 14px">' + icon("bulb", 15)
          + " 检测到刚连错几题 —— 本轮已自动减量。喝口水，慢慢来。</div>"
        : "")
      + ((session.plan && (session.plan.round === 2 || session.plan.due_remaining > 0))
        ? '<div class="fs12 dim mb10 tac" style="max-width:620px;margin:0 auto">'
          + (_roundTxt ? icon("layers", 13) + " " + _roundTxt : "")
          + (_roundTxt && session.plan.due_remaining > 0 ? " · " : "")
          + (session.plan.due_remaining > 0 ? "还有 " + session.plan.due_remaining + " 个到期" : "")
          + "</div>"
        : "")
      + '<div class="ss-workspace"><div class="ss-main-col">'
      + '<div class="fc-stage ss-stage"><div class="fc ss-wordcard" id="fcard" role="button" tabindex="0" aria-label="单词卡，点击翻面">'
      + '<div class="ss-card-left"><div class="fc-face fc-front" id="fcFront"></div><div class="fc-face fc-back" id="fcBack"></div></div>'
      + '<aside class="ss-card-right">'
      + '<div class="ss-img-box" id="ssImgBox"></div>'
      + '<div class="ss-img-btns">'
      + '<button type="button" class="btn btn-ghost ss-side-btn" id="ssDetailBtn">' + icon("book", 14) + ' 词卡详情</button>'
      + '<button type="button" class="btn btn-ghost ss-side-btn" id="ssFavBtn">' + icon("star", 14) + ' 收藏</button>'
      + '</div><div class="ss-img-cap">原词配图</div></aside>'
      + '</div></div>'
      + '<div class="rate-row hidden-row" id="rateRow">'
      + '<button class="rate-btn r-no" data-q="1">未能想起<small>1 · 完全没印象</small></button>'
      + '<button class="rate-btn r-hard" data-q="2">模糊想起<small>2 · 想得很吃力</small></button>'
      + '<button class="rate-btn r-yes" data-q="4">正常想起<small>3 · 正常回忆</small></button>'
      + '<button class="rate-btn r-easy" data-q="5">已掌握<small>4 · 毫不费力</small></button>'
      + '</div>'
      + '<div class="kbd-hint">点卡片翻面 · 空格翻面 · 1-4 评分 · L 发音 · Esc 退出</div>'
      + '<button type="button" class="ss-queue-toggle" id="ssQueueToggle" aria-expanded="false">学习队列</button>'
      + '</div>'
      + (function () {
        const nNew = (cards || []).filter((c) => c && c.is_new).length;
        const nRev = Math.max(0, (cards || []).length - nNew);
        const nWeak = (typeof weakWords !== "undefined" && weakWords) ? weakWords.length : 0;
        const deckName = ({ zhuanshengben: "专升本核心", zhongkao: "中考核心", siji: "四级核心" })[deck] || (deck || "标准学习");
        const srcLine = _mergedSess ? "中考 + 专升本核心 · 二轮合并" : (deckName + " · 标准学习词库");
        return '<aside class="ws-study-queue ss-queue" aria-label="学习队列">'
          + '<div class="ws-sq-title">学习队列</div>'
          + '<div class="ws-sq-row"><span class="dot new"></span>新词<b>' + nNew + '</b></div>'
          + '<div class="ws-sq-row"><span class="dot rev"></span>复习<b>' + nRev + '</b></div>'
          + '<div class="ws-sq-row"><span class="dot weak"></span>弱词<b>' + nWeak + '</b></div>'
          + '<div class="ws-sq-total"><span>本轮卡片</span><b>' + (cards || []).length + '</b></div>'
          + '<div class="ss-queue-source"><div class="ss-qs-t">词库来源</div><b>' + esc(deckName) + '</b><span>' + esc(srcLine) + '</span></div>'
          + '</aside>';
      })();
    $("quitBtn").onclick = () => confirmExitStudy();  // 中途退出前确认：保留续学进度
    const _qt = $("ssQueueToggle");
    if (_qt) _qt.onclick = () => {
      const q = document.querySelector(".ws-study-queue");
      if (!q) return;
      const open = q.classList.toggle("open");
      _qt.setAttribute("aria-expanded", open ? "true" : "false");
      _qt.textContent = open ? "收起学习队列" : "学习队列";
      sfx.play("tap");
    };
    $("fcard").onclick = (e) => { if (e.target.closest(".listen-btn, #gateBox, #gateCheck, #gateShow, .lb, .lb-input, .fc-more > summary, .ss-card-right, .ss-more > summary")) return; flip(); };
    document.querySelectorAll("#rateRow .rate-btn").forEach((b) => {
      b.onclick = () => answer(parseInt(b.dataset.q, 10));
    });
    const _sdb = $("ssDetailBtn"); if (_sdb) _sdb.onclick = (e) => { e.stopPropagation(); const cc = cur(); if (cc) openWordCard(cc.word || cc.word_secret || ""); };
    const _sfb = $("ssFavBtn"); if (_sfb) _sfb.onclick = async (e) => {
      e.stopPropagation();
      const cc = cur(); if (!cc || _sfb.disabled) return;
      const w = cc.word || cc.word_secret || ""; if (!w) return;
      _sfb.disabled = true;
      try {
        const r = await apiPost("/api/words/collect", { word: w, source: "学习页" });
        _sfb.innerHTML = icon("check", 14) + " 已收藏"; _sfb.classList.add("on");
        toast((r && (r.status || (r.already ? "已在生词本中" : "已收藏"))) || "已收藏", "ok", 1600);
      } catch (err) { _sfb.disabled = false; toast(err.message || "收藏失败", "err"); }
    };
    showCard();
  }


  /* ---------- 拼写训练 v2（冷静蓝绿「书房风」，与热血打字红黑战斗风区分） ---------- */
  function renderSpellSession() {
    focusMode(true);
    document.body.classList.remove("study-studio-page");
    document.body.classList.add("study-focus-page");
    app.innerHTML =
      '<div class="session-bar">'
      + '<button class="btn btn-ghost" id="quitBtn">' + icon("chevL", 15) + "退出</button>"
      + '<div class="pbar grow"><div id="pFill" style="width:0%"></div></div>'
      + '<span class="fs12 dim mono" id="pText"></span>'
      + '<span class="streak-flame" id="streakFlame">' + icon("flame", 17) + '<span class="num" id="streakNum">0</span></span>'
      + "</div>"
      + '<div class="fc-stage spell-stage spell-v2"><div class="card spell-card" id="spellCard">'
      + '<div class="spell-mascot">' + icon("headphones", 22) + "</div>"
      + '<div class="tac"><span class="pill blue">拼写训练 · 听音写词</span></div>'
      + '<div id="spellBody"></div>'
      + '<div class="btn-row mt16" style="justify-content:center;flex-wrap:wrap">'
      + '<button class="btn btn-ghost" id="spellListen">' + icon("volume", 15) + "再听一遍</button>"
      + '<button class="btn btn-ghost" id="spellSlow">' + icon("clock", 15) + "慢速</button>"
      + '<button class="btn btn-ghost" id="spellEx">' + icon("volume", 15) + "听例句</button>"
      + '<button class="btn btn-ghost" id="spellShow">' + icon("eye", 15) + "提示</button>"
      + "</div>"
      + '<div class="tac"><span class="pill ' + (spellModeOf() === "hint" ? "gold" : "blue") + '">' + (spellModeOf() === "hint" ? "半盲 · 提示字母" : "全盲 · 全靠听") + "（本轮锁定，入口可选）</span></div>"
      + '<div id="spellBox"></div>'
      + '<button class="btn btn-primary btn-block mt12" id="spellCheck">' + icon("check", 15) + "检查拼写</button>"
      + '<div id="spellFb"></div>'
      + "</div></div>"
      + '<div class="kbd-hint">在框里输入单词后回车检查 · 慢速可反复磨耳朵</div>';
    spellSlowOn = false;
    $("quitBtn").onclick = () => confirmExitStudy();
    $("spellListen").onclick = spellListen;
    $("spellSlow").onclick = () => { spellSlowOn = !spellSlowOn; $("spellSlow").classList.toggle("active", spellSlowOn); sfx.play("tap"); if (spellSlowOn) spellListen(); };
    $("spellEx").onclick = () => { const c = cur(); if (c && c.example) speak(c.example); };
    $("spellShow").onclick = () => spellShowHint();
    $("spellCheck").onclick = () => checkSpell();
    spellListenRef = spellListen;
    showSpellCard();
  }
  /* 打字格输入（全盲/半盲）：每字母一条下划线，永远一排，隐藏光标 */
  function spellModeOf() { return spellModeChoice; }
  /* 半盲：系统已显示部分字母（第 1、4、7…个），用户只需补空位。
     判定前把提示字母插回成完整词，兼容"只补空位"和"全打一遍"两种输入 */
  function spellEffective(c, raw) {
    const w = String(c.word_secret || c.word || "");
    if (spellModeOf() !== "hint" || !w) return raw;
    const hintN = w.split("").filter((_, i) => shouldHintLetter(i)).length;
    if (raw.length !== w.length - hintN) return raw; // 不是只补空位（多半是全打了），直接比
    let out = "", t = 0;
    for (let i = 0; i < w.length; i++) {
      if (shouldHintLetter(i)) out += w[i];
      else out += raw[t++] || "";
    }
    return out;
  }
  function shouldHintLetter(i) { return i === 0 || i % 3 === 0; }
  function letterBoxHtml(word, id, mode, mc, full) {
    const w = String(word || "");
    const n = w.length;
    // 已显示的字母 = 锁定格（pre），输入框只收空位字母
    const blanks = n - w.split("").filter((_, i) => mode === "hint" && shouldHintLetter(i)).length;
    const fs = n > 16 ? 15 : n > 12 ? 18 : n > 9 ? 22 : 27;
    let slots = "";
    for (let i = 0; i < n; i++) {
      const show = mode === "hint" && shouldHintLetter(i);
      slots += "<span class=\"lb" + (show ? " pre" : "") + "\" data-i=\"" + i + "\">" + (show ? esc(w[i]) : "") + "</span>";
    }
    // full=true：允许整词输入（maxlength=字母数），只补空位也照常工作
    return "<div class=\"letter-box" + (mc ? " mc-w-" + (mc === "adj_v" ? "adjv" : mc) : "") + "\" data-len=\"" + n + "\" style=\"--lbfs:" + fs + "px\">" + slots
      + "<input class=\"lb-input\" id=\"" + id + "\" maxlength=\"" + (full ? n : blanks) + "\" autocomplete=\"off\" autocapitalize=\"off\" spellcheck=\"false\" aria-label=\"拼写单词\"></div>";
  }
  function bindLetterBox(id, onEnter, full) {
    const input = $(id); if (!input) return;
    const box = input.closest(".letter-box");
    const slots = box ? box.querySelectorAll(".lb") : [];
    const update = () => {
      const v = input.value;
      // 整词输入：按位置铺满格子，但「已给提示字母」的锁定格永不覆盖（半盲提示必须定死）
      if (full && slots.length && v.length >= slots.length) {
        slots.forEach((s, i) => {
          if (s.classList.contains("pre")) return;
          s.textContent = v[i] || "";
          s.classList.toggle("filled", !!v[i]);
        });
        return;
      }
      let bi = 0; // 只消费输入里的字母，逐个填空位格
      slots.forEach((s) => {
        if (s.classList.contains("pre")) return; // 已显示字母：锁定格，不可输入也不覆盖
        s.textContent = v[bi] || "";
        s.classList.toggle("filled", !!v[bi]);
        bi++;
      });
    };
    input.addEventListener("input", update);
    input.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); onEnter && onEnter(); } });
    return update;
  }
  /* ---------- 拼写门禁（复习卡先拼后翻，2026-11 v2 方案） ---------- */
  /* 严格判定（2026-11 用户拍板）：大小写、连字符、空格都要一致，只去首尾空白 */
  function normWord(s) { return String(s == null ? "" : s).trim(); }

  /* 半盲提示：第 1/4/7… 个字母已给，用户只补空位（复用拼写训练规则） */
  function gateEffective(c, raw) {
    const w = String(c.word_secret || "");
    const hintN = w.split("").filter((_, i) => shouldHintLetter(i)).length;
    if (raw.length !== w.length - hintN) return raw;
    let out = "", t = 0;
    for (let i = 0; i < w.length; i++) {
      if (shouldHintLetter(i)) out += w[i]; else out += raw[t++] || "";
    }
    return out;
  }

  function checkGate() {
    if (answering || gatePassed) return;   // 拼对后忽略重复点击，防止二次翻转
    const c = cur();
    const inp = $("gateInput");
    const raw = ((inp && inp.value) || "").trim();
    if (!raw) { toast("先把单词敲出来", "gold"); return; }
    const typed = gateEffective(c, raw);
    if (normWord(typed) === normWord(c.word_secret || c.word)) {
      gatePassed = true;
      sfx.play("correct");
      flip();                       // 拼对 → 翻面核对，进入自评
      return;
    }
    gateTries++;
    gateSpelling = typed;
    if (gateTries >= 2) { gateReveal("typo"); return; }
    sfx.play("wrong");
    const fb = $("gateFb");
    if (fb) fb.innerHTML = '<div class="gate-tip">正确写法（红格是你拼错的字母）</div>'
      + '<div class="gate-diff">' + spellDiff(c.word_secret || "", typed) + "</div>";
    toast("差一点，再试一次（大小写、连字符都要一致；错两次直接给答案）", "gold", 2600);
    if (inp) { inp.value = ""; inp.focus(); }
    const box = $("gateBox");
    if (box) box.querySelectorAll(".lb:not(.pre)").forEach((s) => { s.textContent = ""; s.classList.remove("filled"); });
  }

  /* 拼错两次：拼写单独记错，翻面后按词义自评（不再自动判 Again）；
     主动点「看答案」：仍按没想起来处理（quality=1）。
     W1（2026-12）：拼写能力与记忆评分解耦。 */
  function gateReveal(reason) {
    if (answering || gatePassed) return;   // 已翻面/已提交则忽略
    const typed = (($("gateInput") && $("gateInput").value) || "").trim();
    gateSpelling = typed || gateSpelling || "zzz";
    gateReason = reason || "giveup";
    gatePassed = true; gateFailed = true;
    flip();
    if (gateReason === "giveup") {
      $("rateRow").classList.add("hidden-row");
      setTimeout(() => { if (!answering) answer(1, gateSpelling); }, 2400);
      return;
    }
    toast("拼写已记错（spelling 维度单独统计）；请按词义回忆自评", "gold", 3200);
  }

  function showSpellCard() {
    answering = false;
    const c = cur();
    $("pFill").style.width = (idx / cards.length * 100) + "%";
    $("pText").textContent = (idx + 1) + " / " + cards.length;
    $("spellBody").innerHTML =
      '<div class="tac mb8"><span class="pill blue">复习 · 学过的词</span></div>'
      + '<div class="spell-phon">/' + esc(mainPhonetic(c.phonetic) || "…") + '/</div>'
      + (c.phonemes && c.phonemes.length ? '<div class="ph-chips" style="margin-top:8px">' + c.phonemes.map((p) => '<span class="ph-chip">/' + esc(p.ipa) + "/</span>").join("") + "</div>" : "")
      + (c.image_url
        ? '<div class="spell-img"><img src="' + esc(c.image_url) + '" alt="" loading="lazy"></div>'
          + '<button class="btn btn-ghost mini" id="spellMeanBtn">' + icon("eye", 13) + " 看中文释义</button>"
          + '<div class="spell-mean hidden" id="spellMean">' + esc(c.meaning || "") + "</div>"
        : '<div class="spell-mean">' + esc(c.meaning || "") + "</div>")
      // 有图时不显示例句：例句里通常就含目标词，等于把答案写出来
      + (c.example && !c.image_url ? '<div class="spell-ex">' + coloredWords(c.example, c.example_roles) + "</div>" : "")
      + (c.example_cn && !c.image_url ? '<div class="spell-cn">' + esc(c.example_cn) + "</div>" : "")
      + '<div class="hidden" id="spellHint"><span class="spell-hint-inner">' + icon("bulb", 13) + " " + esc(c.mnemonic || "听发音，注意元音和辅音的拼写规律") + "</span></div>";
    warmTts([c.word_secret, c.example]);
    $("spellFb").innerHTML = "";
    const sm = spellModeOf();
    const sb = $("spellBox");
    if (sb) sb.innerHTML = letterBoxHtml(c.word_secret || c.word, "spellInput", sm, c.multiclass, true);
    const sinp = $("spellInput");
    if (sinp) { sinp.disabled = false; bindLetterBox("spellInput", () => checkSpell(), true); sinp.focus(); }
    // 看图拼写：中文释义默认收起，卡住再展开
    const smb = $("spellMeanBtn");
    if (smb) smb.onclick = () => {
      const m = $("spellMean");
      if (m) { m.classList.toggle("hidden"); sfx.play("tap"); }
    };
    cardShownAt = performance.now();
    sfx.play("flip");
    // 拼写训练：进卡自动听发音（听音写词，百分百落实；answering 时跳过防抢答）
    setTimeout(() => { if (!answering) spellListen(); }, 400);
  }
  function spellListen() {
    const c = cur();
    if (!c) return;
    playAudio(c.audio_url, c.word_secret || c.word, spellSlowOn ? { slow: true } : {});
  }
  function spellShowHint() { const h = $("spellHint"); if (h) { h.classList.remove("hidden"); sfx.play("tap"); } }
  function spellDiff(word, typed) {
    const w = String(word || ""), t = String(typed || "");
    let html = "";
    for (let i = 0; i < w.length; i++) {
      const cls = t[i] === w[i] ? "ok" : "bad";
      html += '<span class="spell-ltr ' + cls + '">' + esc(w[i]) + "</span>";
    }
    if (t.length > w.length) html += '<span class="spell-extra">+多打 ' + (t.length - w.length) + " 字符</span>";
    return html;
  }
  async function checkSpell() {
    if (answering) return;
    const c = cur();
    const typed = spellEffective(c, $("spellInput").value.trim());
    if (!typed) { toast("先敲一个单词再检查呀", "gold"); return; }
    answering = true;
    const rt = Math.round(performance.now() - cardShownAt);
    try {
      const r = await apiPost("/api/sessions/" + session.session_id + "/answer",
        { word_id: c.word_id, quality: 3, response_time_ms: rt, spelling: typed });
      const flame = $("streakFlame"), sn = $("streakNum");
      sn.textContent = r.streak;
      flame.classList.toggle("lit", r.streak >= 2);
      sfx.play(r.correct ? "correct" : "wrong");
      if (!r.correct) spellWrong.push(Object.assign({}, c, { word: r.word || "" }));
      $("spellFb").innerHTML =
        '<div class="fb-panel ' + (r.correct ? "good" : "bad") + '">'
        + '<div class="flex" style="font-weight:700">' + icon(r.correct ? "check" : "x", 15)
        + (r.correct ? " 拼对啦！" : " 正确写法：") + "</div>"
        + (r.correct
          ? '<div class="spell-ok-word">' + esc(r.word || c.word || "") + "</div>"
          : '<div class="spell-ltrs">' + spellDiff(r.word, typed) + "</div>")
        + (r.meaning ? '<div class="fb-row dim">' + esc(r.meaning) + "</div>" : "")
        + (r.collected ? '<div class="fb-row dim">' + icon("book", 12) + " 已自动加入生词本</div>" : "")
        + "</div>";
      $("spellInput").disabled = true;
      if (r.quality < 5 && c.word && !weakWords.includes(c.word_id)) weakWords.push(c.word_id);
      if (r.session_done || idx >= cards.length) {
        $("pFill").style.width = "100%";
        setTimeout(finishSpell, 550);
      } else {
        // 服务端是下一张卡的权威：重学同一个词不推进主卡，换主卡才 idx++
        const sameWord = r.next_card && r.next_card.word_id === c.word_id;
        if (!sameWord) idx++;
        if (r.next_card) cards[idx] = r.next_card;
        progressSave("study", { deck: deck, mode: "spelling", idx: idx, total: cards.length });
        setTimeout(showSpellCard, 950);
      }
    } catch (e) { toast(e.message, "err"); answering = false; }
  }
  async function finishSpell() {
    spellListenRef = null;
    focusMode(false);
    let f = null;
    try { f = await apiPost("/api/sessions/" + session.session_id + "/finish"); } catch (e) {}
    sfx.play("complete");
    const acc = cards.length ? Math.round((cards.length - spellWrong.length) / cards.length * 100) : 0;
    app.innerHTML =
      '<div class="card celebrate">'
      + '<div class="cel-badge" id="celBadge">' + icon("check", 40) + "</div>"
      + '<h2 style="font-size:22px">拼写训练完成</h2>'
      + '<div class="dim fs13 mt8">' + (acc >= 85 ? "耳朵和手都记住了，太稳了。" : "错的就是要补的——点「重默错词」再来一轮。") + "</div>"
      + '<div class="mt20">' + ringSVG(acc, 130, "拼写正确率") + "</div>"
      + '<div class="grid grid-3 mt20">'
      + miniStat(cards.length - spellWrong.length, "拼对") + miniStat(spellWrong.length, "还没记住") + miniStat((f && f.streak_best) || 0, "最佳连胜")
      + "</div>"
      + '<div class="btn-row mt26" style="justify-content:center">'
      + '<button class="btn btn-primary btn-lg" id="sAgain">' + icon("refresh", 16) + "再练一组</button>"
      + (spellWrong.length ? '<button class="btn btn-blue" id="sWrong">' + icon("pencil", 15) + "重默错词（" + spellWrong.length + "）</button>" : "")
      + '<a class="btn btn-ghost" href="/">' + icon("home", 15) + "回首页</a>"
      + "</div></div>";
    setTimeout(() => burstOn($("celBadge")), 250);
    $("sAgain").onclick = () => startSession("spelling");
    if (spellWrong.length) $("sWrong").onclick = () => dictate(spellWrong);
    session = null;
  }

  function highlightWord(text, word) {
    if (!word) return text;
    const safe = word.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    try { return text.replace(new RegExp("(" + safe + ")", "gi"), "<mark>$1</mark>"); }
    catch (e) { return text; }
  }
  /* 键盘只用于输入框打字，全局无任何快捷键（避免键位冲突） */

  function cur() { return cards[idx]; }

  function cardPosOf(c) {
    if (c && c.pos) return String(c.pos);
    const m = String((c && c.meaning) || "").trim().match(/^((?:n|v|vt|vi|adj|adv|prep|conj|pron|num|art|int|aux|modal|phr)\.)\s*/i);
    if (m) return m[1].toLowerCase();
    const wf = c && c.word_forms && c.word_forms.forms;
    if (wf && wf.length && wf[0].pos) return wf[0].pos;
    return "词汇";
  }
  function imgPanelHtml(c) {
    const src = (c && (c.image_url || c.front_image_url)) || "";
    return '<div class="ss-img-ph">' + icon("camera", 34) + '<span>暂无配图</span></div>'
      + (src ? '<img src="' + esc(src) + '" alt="' + esc((c && c.word) || "") + '" referrerpolicy="no-referrer"'
        + ' onload="this.parentNode.classList.add(\'loaded\')"'
        + ' onerror="this.parentNode.classList.add(\'noimg\');this.remove()">' : "");
  }
  function renderSidePanel(c) {
    const box = $("ssImgBox");
    if (box) { box.className = "ss-img-box"; box.innerHTML = imgPanelHtml(c); }
    const db = $("ssDetailBtn"); if (db) db.disabled = !(c && (c.word || c.word_secret));
    const fb = $("ssFavBtn"); if (fb) { fb.disabled = false; fb.classList.remove("on"); fb.innerHTML = icon("star", 14) + " 收藏"; }
  }
  function showCard() {
    flipped = false; answering = false; exIdx = 0;
    gateTries = 0; gatePassed = false; gateFailed = false; gateSpelling = ""; gateReason = "";
    const c = cur();
    const fc = $("fcard");
    fc.classList.remove("flipped", "correct-flash", "wrong-flash");
    $("rateRow").classList.add("hidden-row");
    const _nx = (cards || []).slice(idx + 1, idx + 4).map((x) => x && x.word).filter(Boolean);
    warmTts([c.word].concat((c.examples || []).map((e) => e.en).filter(Boolean).slice(0, 3), _nx));
    /* 单字母词（a / I）没有可填的空位，跳过拼写门禁（后端已置 false，这里兼容旧会话） */
    const gate = !!c.spell_required && String(c.word_secret || c.word || "").length > 1;   // 复习卡拼写门禁：先拼后翻
    /* 门禁卡布局（单主操作）：
       释义 → 音标 + 喇叭 → [场景图] → 输入格 → 主按钮「检查拼写」→ 弱化文字链「看答案」
       例句与词卡图一律到翻面才出现。 */
    const _pos = cardPosOf(c);
    const _phon = '<div class="ss-phon-line"><span class="fc-phonetic">/' + esc(mainPhonetic(c.phonetic) || "…") + '/</span>'
      + '<button type="button" class="icon-btn listen-btn ss-audio-btn" title="听发音" aria-label="听发音">' + icon("volume", 16) + '</button></div>';
    const _wordLine = '<div class="ss-word-line"><span class="fc-word ' + mcWordClass(c.multiclass) + '">' + esc(c.word || c.word_secret || "") + '</span>'
      + '<span class="ss-pos">' + esc(_pos) + '</span></div>';
    const _front = gate
      ? '<div class="gate-head">'
        + '<span class="pill blue">复习 · 先拼后翻</span>'
        + (c.is_recall ? '<span class="pill gold" style="margin-left:6px">回访 · 老词抽查</span>' : "")
        + _phon.replace('class="icon-btn listen-btn ss-audio-btn"', 'class="icon-btn listen-btn ss-audio-btn" id="gateListen"')
        + '<div class="gate-mean">' + esc(c.meaning || "") + "</div></div>"
        + '<div id="gateBox"></div>'
        + '<div id="gateFb" class="tac"></div>'
        + '<button class="btn btn-primary btn-block gate-check-btn" id="gateCheck">' + icon("check", 16) + " 检查拼写</button>"
        + '<button class="gate-skip" id="gateShow">想不起来？看答案</button>'
      : _wordLine + _phon
        + (c.is_new ? '<span class="pill green ss-tag">新词 · 先学再看</span>' : '<span class="pill blue ss-tag">复习 · 先回忆再核对</span>')
        + '<div class="ss-instr">' + icon("eye", 14) + (c.is_new ? "先猜词义，再点击卡片查看答案" : "回想词义，点击卡片核对答案") + "</div>"
        + '<div class="fc-ex" id="fcEx"></div>';
    $("fcFront").innerHTML = _front;
    if (gate) {
      const gb = $("gateBox");
      if (gb) gb.innerHTML = letterBoxHtml(c.word_secret || "", "gateInput", "hint", c.multiclass, true)
        + '<div class="gate-hint">Enter 检查 · 半盲已给第 1/4/7 个字母</div>';
      const gi = $("gateInput");
      if (gi) { bindLetterBox("gateInput", () => checkGate(), true); gi.focus(); }
      $("gateCheck").onclick = (e) => { e.stopPropagation(); checkGate(); };
      $("gateShow").onclick = (e) => { e.stopPropagation(); gateReveal("giveup"); };
      const _gl = $("gateListen"); if (_gl) _gl.onclick = (e) => { e.stopPropagation(); listen(); };
    }
    document.querySelectorAll("#fcard .listen-btn").forEach((_lb) => { _lb.onclick = (e) => { e.stopPropagation(); listen(); }; });
    renderSidePanel(c);
    renderFrontEx();
    // 图片加载完再重算卡片高度：sizeCard() 跑在图片加载前，会把图裁成 0 高
    const _fi = $("fcFront").querySelector(".fc-img img");
    if (_fi) {
      if (_fi.complete && _fi.naturalWidth) sizeCard();
      else _fi.onload = () => sizeCard();
    }
    /* 渐进披露：默认只给 释义 + 例句 + 谐音钩子；记忆法/变形/词根等折叠进「展开更多」（ADHD 防信息淹没，INTJ 可深挖） */
    const extras = [];
    if (c.mnemonic) extras.push({ t: "记忆法", h: '<div class="fc-block fc-mnemonic"><div class="b-t">' + icon("bulb", 13) + "记忆法</div>" + esc(c.mnemonic) + "</div>" });
    if (c.word_forms) extras.push({ t: "单词变形", h: '<div class="fc-block fc-forms"><div class="b-t">' + icon("layers", 13) + "单词变形（词性转换 · 专升本就考这个）</div>"
          + '<div class="wf-grid">'
          + c.word_forms.forms.map((x) =>
              '<button class="wf-chip wf-' + posCls(x.pos) + '" data-w="' + esc(x.form) + '"><span class="wf-pos">' + esc(x.pos) + "</span>"
              + '<span class="wf-w">' + esc(x.form) + "</span>"
              + '<span class="wf-zh">' + esc(x.zh) + "</span></button>").join("")
          + "</div></div>" });
    if (c.affix && (c.affix.prefix || c.affix.suffix)) extras.push({ t: "词根词缀", h: '<div class="fc-block fc-affix"><div class="b-t">' + icon("layers", 13) + "词根词缀（拆开更好记）</div><div class=\"affix-row\">"
          + (c.affix.prefix ? '<span class="afx pre">' + esc(c.affix.prefix) + '<i>' + esc(c.affix.prefix_mean) + "</i></span>" : "")
          + '<span class="afx root">' + esc(c.affix.root)
          + (c.affix.root_mean ? '<i>' + esc(c.affix.root_mean) + "</i>" : "") + "</span>"
          + (c.affix.suffix ? '<span class="afx suf">' + esc(c.affix.suffix) + '<i>' + esc(c.affix.suffix_mean) + "</i></span>" : "")
          + "</div></div>" });
    if (c.related && c.related.length) extras.push({ t: "派生词", h: '<div class="fc-block fc-related"><div class="b-t">' + icon("link", 13) + '派生词 · 一起记（点词看卡）</div><div class="chips afx-chips" id="derivBox"></div></div>' });
    if (c.confusable && c.confusable.length) extras.push({ t: "形近辨析", h: '<div class="fc-block fc-confusable"><div class="b-t">' + icon("alert", 13) + "形近词辨析（易混陷阱）</div>"
          + c.confusable.map((g) => '<div class="cf-row"><div class="cf-words">' + g.words.map(esc).join(" vs ") + "</div>"
            + '<div class="cf-zh">' + esc(g.zh) + "</div>"
            + '<div class="cf-diff">' + esc(g.diff) + "</div>"
            + '<div class="cf-tip">' + esc(g.tip) + "</div></div>").join("")
          + "</div>" });
    if (c.phonemes && c.phonemes.length) extras.push({ t: "音素拆解", h: '<div class="ph-chips" style="margin-top:12px">' + c.phonemes.map((x) => '<span class="ph-chip">/' + esc(x.ipa) + "/</span>").join("") + "</div>" });
    const moreHtml = ((c.collocations && c.collocations.length) ? '<div class="fc-block fc-coll"><div class="b-t">' + icon("layers", 13) + "常考搭配"
        + (c.collocations.some((x) => x.src === "真题") ? ' <span class="pill red" style="padding:0 6px;font-size:9px">真题高频</span>' : "")
        + (c.collocations.length > 3 ? '<span style="margin-left:auto;font-size:10px;color:var(--faint);font-weight:400">共 ' + c.collocations.length + ' 条</span>' : "") + "</div>"
        + c.collocations.slice(0, 3).map((x) => '<div class="coll-row' + (x.src === "真题" ? " wz" : "") + '"><span class="coll-p">' + esc(x.p) + "</span>"
          + '<span class="coll-m">' + esc(x.m) + "</span></div>").join("") + "</div>" : "")
      + (c.homophone ? '<div class="fc-block fc-homophone"><div class="b-t">' + icon("zap", 13) + "谐音记 · " + esc(c.homophone.phon || "") + "</div>"
        + esc(c.homophone.text) + "</div>" : "")
      + (extras.length ? extras.map((x) => x.h).join("") : "");
    const _backHead = '<div class="ss-l-head"><div class="ss-word-line"><span class="fc-word fc-back-word ' + mcWordClass(c.multiclass) + '">'
      + esc(c.word || c.word_secret || "") + '</span><span class="ss-pos">' + esc(_pos) + "</span></div>" + _phon + "</div>";
    $("fcBack").innerHTML = _backHead
      + '<div class="fc-meaning">' + esc(c.meaning || "（暂无释义）") + countBadge(c.countability) + pluralBadge(c.plural) + multiclassBadge(c.multiclass) + "</div>"
      + (c.example ? '<div class="fc-block ss-example"><div>' + coloredWords(c.example, c.example_roles) + "</div>"
        + (c.example_cn ? '<div class="b-cn">' + esc(c.example_cn) + "</div>" : "") + "</div>" : "")
      + (moreHtml ? '<details class="fc-more ss-more"><summary>' + icon("layers", 14) + ' 展开更多：常考搭配 / 词汇变形 / 词根词缀 / 派生词</summary>'
        + '<div class="fc-extra">' + moreHtml + "</div></details>" : "");
    document.querySelectorAll("#fcBack .fc-more > summary").forEach((s) => {
      s.addEventListener("click", (e) => e.stopPropagation());
    });
    document.querySelectorAll("#fcBack .wf-chip").forEach((b) => {
      b.onclick = (e) => { e.stopPropagation(); if (b.dataset.w) speak(b.dataset.w); };
    });
    // 派生词 chips → 当前窗口弹出该词单词卡(openWordCard: 释义/音标/真题频次/常考搭配/收藏)
    const dbox = $("derivBox");
    if (dbox && c.related && c.related.length) {
      c.related.forEach((rw) => {
        const b = document.createElement("button");
        b.type = "button";
        b.className = "chip mini deriv-chip";
        b.textContent = rw;
        b.onclick = (e) => { e.stopPropagation(); openWordCard(rw); };
        dbox.appendChild(b);
      });
    }
    sizeCard();
    updateProgress();
    cardShownAt = performance.now();
    const stage = document.querySelector(".fc-stage");
    stage.classList.remove("card-enter"); void stage.offsetWidth; stage.classList.add("card-enter");
    if (c.is_new) autoSpeakNewCard(c);   // 新卡进卡即自动读单词+例句
  }
  /* 自动播放：单词原声 →（播完）→ 当前例句原声（调用时机已保证安全：新卡进卡即读，复习翻面核对后读） */
  function autoSpeakNewCard(c) {
    const w = c && (c.word || c.word_secret);
    if (!w) return;
    const token = ++autoSpeakSeq;
    const exs = frontExs();
    const exText = exs && exs[0] ? exs[0].en : (c.example || "");
    speak(w, {
      onEnd: () => { if (token === autoSpeakSeq && exText) speak(exText); },
    });
  }


  /* ---------- 例句沉浸（不背单词式：多个真实例句逐句滑动猜义） ---------- */
  function frontExs() {
    const c = cur();
    if (c.examples && c.examples.length) return c.examples;
    return c.example ? [{ en: c.example, cn: c.example_cn || "", src: "词典" }] : [];
  }
  function renderFrontEx() {
    const exs = frontExs();
    const box = $("fcEx");
    if (!box) return;
    if (!exs.length) { box.innerHTML = ""; return; }
    exIdx = Math.max(0, Math.min(exIdx, exs.length - 1));
    const e = exs[exIdx];
    const multi = exs.length > 1;
    let h = '<div class="fc-ex-src">' + icon("book", 12) + " 例句 " + (multi ? (exIdx + 1) + "/" + exs.length + " · 猜猜它在这句里的意思" : "· 猜猜它在这句里的意思")
      + (e.src === "真题" ? ' <span class="pill red" style="padding:0 6px;font-size:10px">真题</span>' : ' <span class="pill green" style="padding:0 6px;font-size:10px">词典</span>')
      + "</div>"
      + '<div class="fc-ex-text">' + coloredWords(e.en, e.roles, cur().word) + "</div>"
      + (e.cn ? '<div class="fc-ex-cn">' + esc(e.cn) + "</div>" : "");
    if (multi) {
      h += '<div class="btn-row" style="justify-content:center;margin-top:10px">'
        + '<button class="btn btn-ghost ex-prev"' + (exIdx === 0 ? " disabled" : "") + ">" + icon("chevL", 13) + "上一句</button>"
        + '<button class="btn btn-ghost" id="fcExListen">' + icon("volume", 14) + "听这句</button>"
        + '<button class="btn btn-ghost ex-next"' + (exIdx >= exs.length - 1 ? " disabled" : "") + ">下一句 " + icon("chevR", 13) + "</button>"
        + "</div>";
    } else {
      h += '<div class="btn-row" style="justify-content:center;margin-top:10px">'
        + '<button class="btn btn-ghost" id="fcExListen">' + icon("volume", 14) + "听例句</button>"
        + "</div>";
    }
    box.innerHTML = h;
    const l = box.querySelector("#fcExListen");
    if (l) l.onclick = (ev) => { ev.stopPropagation(); speak(e.en); sfx.play("tap"); };
    const nx = box.querySelector(".ex-next");
    if (nx) nx.onclick = (ev) => { ev.stopPropagation(); exIdx++; renderFrontEx(); sfx.play("tap"); };
    const pv = box.querySelector(".ex-prev");
    if (pv) pv.onclick = (ev) => { ev.stopPropagation(); exIdx--; renderFrontEx(); sfx.play("tap"); };
  }
  function nextEx() {
    if (flipped || answering) return;
    const exs = frontExs();
    if (exs.length > 1 && exIdx < exs.length - 1) { exIdx++; renderFrontEx(); sfx.play("tap"); }
  }

  function posCls(pos) {
    const p = String(pos || "");
    if (p.indexOf("v.") === 0) return "v";
    if (p.indexOf("n.") === 0) return "n";
    if (p.indexOf("adj.") === 0) return "a";
    if (p.indexOf("adv.") === 0) return "ad";
    return "o";
  }
  /* 实测卡片某一面真正的内容高度（绝对定位撑满时 scrollHeight 会失真） */
  function faceContentHeight(face) {
    const cs = getComputedStyle(face);
    const padTop = parseFloat(cs.paddingTop) || 0;
    const padBottom = parseFloat(cs.paddingBottom) || 0;
    const kids = [...face.children];
    if (!kids.length) return padTop + padBottom;
    const first = kids[0].getBoundingClientRect();
    const last = kids[kids.length - 1].getBoundingClientRect();
    return Math.ceil((last.bottom - first.top) + padTop + padBottom);
  }
  function sizeCard() {
    const fc = $("fcard");
    if (!fc) return;
    if (fc.classList.contains("ss-wordcard")) { fc.style.height = ""; return; }
    const face = flipped ? $("fcBack") : $("fcFront");
    fc.style.height = Math.max(360, faceContentHeight(face)) + "px";
  }
  function flip() {
    if (answering) return;
    const _gc = cur();
    // 拼写门禁：复习卡拼对（或点「看答案」）之前不许翻面
    if (_gc && _gc.spell_required && !gatePassed) {
      toast("先拼出这个单词（或点「看答案」）", "gold");
      sfx.play("tap");
      return;
    }
    // 可来回翻：再点一次翻回正面看单词，评分按钮随翻面显示/收起
    flipped = !flipped;
    // 翻到背面=已核对答案 → 自动读单词+例句（复习卡也百分百落实）
    if (flipped) {
      const _c = cur();
      if (_c && _c.image_hidden && !_c._imgTried) {
        const _w = _c.word || "";
        if (_w) {
          _c._imgTried = true;
          apiGet("/api/words/lookup?word=" + encodeURIComponent(_w)).then((_d) => {
            if (_d && _d.image_url && cur() === _c) {
              _c.image_url = _d.image_url; _c.image_hidden = false;
              const _box = $("ssImgBox");
              if (_box) { _box.className = "ss-img-box"; _box.innerHTML = imgPanelHtml(_c); }
            }
          }).catch(() => {});
        }
      }
      if (_c && _c.word) setTimeout(() => {
        if (flipped && cur() === _c) autoSpeakNewCard(_c);   // 仍是这张卡且翻面才读
      }, 200);
    }
    $("fcard").classList.toggle("flipped", flipped);
    $("rateRow").classList.toggle("hidden-row", !flipped);
    sizeCard();
    // 背面配图加载后同样要重算高度，否则图会被裁掉
    const _bi = $("fcBack").querySelector(".fc-img img");
    if (_bi && !_bi.complete) _bi.onload = () => sizeCard();
    sfx.play("flip");
  }
  function listen() {
    const c = cur();
    if (!c) return;
    // 拼写门禁卡：单词文本不下发，走服务端发音地址
    if (c.audio_url) playAudio(c.audio_url, c.word_secret || c.word || "");
    else speak(c.word || c.word_secret || "");
  }


  function updateProgress() {
    $("pFill").style.width = (idx / cards.length * 100) + "%";
    $("pText").textContent = (idx + 1) + " / " + cards.length;
  }

  /* ---------- 作答 ---------- */
  async function answer(q, spelling) {
    if (!flipped || answering) return;
    answering = true;
    const c = cur();
    const rt = Math.round(performance.now() - cardShownAt);
    const _body = { word_id: c.word_id, quality: q, response_time_ms: rt };
    // 拼写门禁：服务端复判拼写（显式 spelling 优先——看答案/拼错时传错误串）
    if (spelling != null) _body.spelling = spelling;
    else if (c.spell_required && c.word_secret) {
      _body.spelling = (gateFailed && gateReason === "typo") ? (gateSpelling || "zzz") : c.word_secret;
    }
    // V3 客观行为上报（仅门禁卡）：首次是否答对 / 提交次数 / 是否看答案
    if (c.spell_required && c.word_secret) {
      _body.first_try_correct = (gatePassed && !gateFailed && gateTries === 0) ? 1 : 0;
      _body.attempts = gateTries + 1;
      _body.saw_answer = (gateFailed && gateReason === "giveup") ? 1 : 0;
      _body.hints_used = 0;
    }
    try {
      const r = await apiPost("/api/sessions/" + session.session_id + "/answer", _body);
      const fc = $("fcard");
      fc.classList.add(r.correct ? "correct-flash" : "wrong-flash");
      const flame = $("streakFlame"), sn = $("streakNum");
      sn.textContent = r.streak;
      flame.classList.toggle("lit", r.streak >= 2);
      flame.classList.remove("bump"); void flame.offsetWidth; flame.classList.add("bump");
      sfx.play(r.correct ? "correct" : "wrong");
      if (!r.correct) {
        toast("记不住没关系，过几张会再见它一次" + (r.collected ? "（已自动加入生词本）" : "") + "，看着答案再记一遍", "gold", 2600);
      } else if (r.collected) {
        toast("模糊也收进生词本了，复习时再见它", "gold", 1800);
      }
      if (r.correct && r.streak > 0 && r.streak % 3 === 0) {
        toast(COACH.streak(r.streak), "gold");
        burstOn(flame);
      }
      if (r.quality < 5 && c.word && !weakWords.includes(c.word_id)) weakWords.push(c.word_id);
      if (r.session_done || idx >= cards.length) {
        $("pFill").style.width = "100%";
        setTimeout(finish, 450);
      } else {
        // 服务端是下一张卡的权威：重学同一词不推进；延迟重学插入下一位（不覆盖主卡）
        if (r.next_card) {
          if (r.next_card.word_id === c.word_id) {
            cards[idx] = r.next_card;                    // 同一词重学：占当前槽
          } else if (idx + 1 < cards.length && cards[idx + 1].word_id === r.next_card.word_id) {
            idx += 1; cards[idx] = r.next_card;          // 正常下一张主卡
          } else {
            const found = cards.findIndex((x, i) => i > idx && x.word_id === r.next_card.word_id);
            if (found > -1) cards.splice(found, 1);
            cards.splice(idx + 1, 0, r.next_card);       // 延迟重学卡插入下一位，总卡数 +1
            idx += 1;
          }
        }
        if (mode === "normal" || mode === "micro") progressSave("study", { deck: deck, mode: mode, idx: idx, total: cards.length });
        setTimeout(showCard, 380);
      }
    } catch (e) { toast(e.message, "err"); answering = false; }
  }

  /* ---------- 完成庆祝 ---------- */
  async function finish() {
    progressClear("study"); focusMode(false);
    if (!session) { toast("会话状态已失效，请重新开始", "err"); renderEntry(); return; }  // 防 session 丢失误跳首页
    const dictCards = (allCards && allCards.length ? allCards : cards).slice();  // 默写用全部原始卡（续学也不丢已背的）
    let f;
    try { f = await apiPost("/api/sessions/" + session.session_id + "/finish"); }
    catch (e) { toast(e.message, "err"); renderEntry(); return; }
    sfx.play("complete");
    if (session && session.bedtime) { apiPost("/api/rhythm/bedtime/done", { word_count: (cards || []).length }).catch(() => {}); }
    if (session && session.morning) { apiPost("/api/rhythm/morning/done").catch(() => {}); }
    celebrateCtx = { f: f, dictCards: dictCards, sess: session };
    // 专升本：50 张复习完成 → 直接进入这 50 个词的默写打字（2026-11 用户要求）
    if (deck === "zhuanshengben" && mode === "normal" && dictCards.length) {
      session = null;
      dictate(dictCards);
      return;
    }
    renderCelebrate();
    session = null;
  }
  function renderCelebrate() {
    const ctx = celebrateCtx;
    if (!ctx) { renderEntry(); return; }
    const f = ctx.f, dictCards = ctx.dictCards, sess = ctx.sess;
    const dueLeft = (sess && sess.plan && sess.plan.due_remaining) || 0;
    app.innerHTML =
      '<div class="card celebrate">'
      + '<div class="cel-badge" id="celBadge">' + icon("check", 40) + "</div>"
      + '<h2 style="font-size:22px">' + COACH.done() + "</h2>"
      + '<div class="dim fs13 mt8">' + (f.streak_days > 0 ? "连续打卡 " + f.streak_days + " 天 · " : "") + "明天同一时间，复习会自动等你</div>"
      + (sess && sess.bedtime ? '<div class="fs13 mt8" style="color:var(--gold)">' + icon("moon", 13) + " 睡前清单清完啦，躺下让大脑自己巩固，明天见！</div>" : "")
      + (sess && sess.morning ? '<div class="fs13 mt8" style="color:var(--primary)">' + icon("sun", 13) + " 晨复盘完成，睡眠整合过的词更牢了！</div>" : "")
      + ((sess && sess.plan && sess.plan.due_remaining > 0)
        ? '<div class="fs12 dim mt8">' + icon("clock", 13) + " 今天还有 " + sess.plan.due_remaining + " 个到期没清完，点「再来一组」能接着清。</div>" : "")
      + (f.today ? '<div class="fs12 dim mt8">' + icon("calendar", 13) + " 今日累计：已背 <b>" + (f.today.new + f.today.review) + "</b> 张卡（新词 " + f.today.new + " + 复习 " + f.today.review + "）</div>" : "")
      + '<div class="mt20">' + ringSVG(f.accuracy * 100, 130, "正确率") + "</div>"
      + '<div class="grid grid-4 mt20 stagger">'
      + miniStat(f.new_learned, "新学（词）")
      + miniStat(f.total - f.new_learned, "复习（词）")
      + miniStat(f.streak_best, "最佳连胜")
      + miniStat(fmtDur(f.duration_s), "用时")
      + "</div>"
      + '<div class="btn-row mt26" style="justify-content:center">'
      + '<button class="btn btn-blue btn-lg" id="dictateBtn">' + icon("pencil", 16) + "背诵默写（趁热打铁）</button>"
      + (weakWords.length ? '<button class="btn btn-red btn-lg" id="weakBtn">' + icon("refresh", 16) + "重练错词（" + weakWords.length + "）</button>" : "")
      + '<button class="btn btn-primary btn-lg" id="againBtn">' + icon("refresh", 16)
      + (dueLeft > 0 ? "再加一轮（还有 " + dueLeft + " 个到期）" : "再来一组") + "</button>"
      + '<a class="btn btn-blue" href="/pronounce">' + icon("mic", 15) + "去练发音</a>"
      + '<a class="btn btn-ghost" href="/">' + icon("home", 15) + "回首页</a>"
      + "</div></div>";
    setTimeout(() => burstOn($("celBadge")), 250);
    $("againBtn").onclick = () => startSession(mode);
    $("dictateBtn").onclick = () => dictate(dictCards);
    const wb = $("weakBtn");
    if (wb) wb.onclick = () => startWeak();
    // 一意多词训练入口(一天一次, 标准训练后追加; 不依赖所选词库)
    if (mode === "normal") {
      apiGet("/api/synonym/today").then((d) => {
        if (d && !d.done) {
          const row = document.querySelector(".celebrate .btn-row");
          if (row) {
            const b = document.createElement("button");
            b.className = "btn btn-primary btn-lg";
            b.innerHTML = icon("layers", 16) + " 一意多词 · 一天一次";
            b.onclick = renderSynonym;
            row.insertBefore(b, row.firstChild);
          }
        }
      }).catch(() => {});
    }
  }

  /* ---------- 固定搭配学习（独立 FSRS：到期复习优先 + 新学补足 + 四档自评） ---------- */
  let phrSeq = 0;

  function phraseRatingBtns() {
    return '<div class="flex gap8 mt14 phr-rate" id="phrActions" style="display:none">'
      + '<button class="btn btn-red grow" data-r="1">' + icon("x", 15) + " 忘了</button>"
      + '<button class="btn btn-ghost grow" data-r="2">' + icon("alert", 15) + " 很费力</button>"
      + '<button class="btn btn-green grow" data-r="3">' + icon("check", 15) + " 正常想起</button>"
      + '<button class="btn btn-primary grow" data-r="4">' + icon("bolt", 15) + " 轻松</button>"
      + "</div>";
  }

  function renderPhrase() {
    apiGet("/api/phrase/today").then((d) => {
      if (!d) { toast("固定搭配加载失败", "err"); return; }
      mode = "phrase";
      focusMode(true);
    document.body.classList.remove("study-studio-page");
    document.body.classList.add("study-focus-page");
      if (!(d.cards || []).length) { renderPhraseEmpty(d); return; }
      const saved = progressLoad("phrase");
      const _t = new Date();
      const todayStr = _t.getFullYear() + "-" + String(_t.getMonth() + 1).padStart(2, "0") + "-" + String(_t.getDate()).padStart(2, "0");
      const valid = saved && saved.date === todayStr;
      const cards = (valid && saved.cards && saved.cards.length) ? saved.cards : d.cards;
      let i = (valid && saved.idx != null) ? saved.idx : 0;

      const render = () => {
        if (i >= cards.length) { finishPhrase(d, cards.length); return; }
        const c = cards[i];
        const totalPhr = d.total_phrases || 496;
        const learnedPhr = d.learned || 0;
        const overallPct = Math.max(0, Math.min(100, Math.round(learnedPhr / Math.max(1, totalPhr) * 100)));
        const todayPct = cards.length ? Math.min(100, Math.round(i / cards.length * 100)) : 0;
        const progressHtml = '<div class="card card-pad mt14" id="phrProgress">'
          + '<div class="flex-between fs12"><span>固定搭配总进度 <b>' + learnedPhr + ' / ' + totalPhr + '</b></span><span>' + overallPct + '% · 剩余 ' + (d.unlearned || 0) + '</span></div>'
          + '<div class="pbar gold mt8"><div style="width:' + overallPct + '%"></div></div>'
          + '<div class="flex-between fs12 mt10"><span>今日计划：复习 ' + (d.review_quota || 0) + ' + 新学 ' + (d.new_quota || 0) + ' = ' + (d.per_day || cards.length) + ' 组</span><span>距考试 ' + (d.days_to_exam || 0) + ' 天</span></div>'
          + '<div class="flex-between fs12 mt8"><span>今日进度 ' + i + ' / ' + cards.length + '</span><span>' + todayPct + '%</span></div>'
          + '<div class="pbar mt6"><div style="width:' + todayPct + '%"></div></div></div>';
        const catBadge = c.cat ? '<span class="pill blue">' + esc(c.cat) + "</span>" : "";
        const isRev = c.event_type === "review";
        const evTag = isRev
          ? '<span class="pill gold">到期复习</span>'
          : '<span class="pill green">新搭配</span>';
        const stTag = c.state === "long_term" ? '<span class="pill">长期保持</span>' : "";
        const exs = (c.examples || []).map((e) => '<div class="ex-line"><span class="ex-en">' + esc(e.en) + '</span><span class="ex-cn">' + esc(e.cn) + "</span></div>").join("");
        const syns = (c.synonyms || []).length ? '<div class="phr-row"><b>同义词</b><span class="grow">' + c.synonyms.map((s) => '<span class="pill">' + esc(s) + "</span>").join("") + "</span></div>" : "";
        const usage = c.usage ? '<div class="phr-row"><b>用法</b><span class="grow">' + esc(c.usage) + "</span></div>" : "";
        const diff = c.diff ? '<div class="phr-row"><b>辨析</b><span class="grow">' + esc(c.diff) + "</span></div>" : "";
        const enEx = (c.en_examples || []).length ? '<div class="phr-sec"><div class="phr-sec-t">' + icon("type", 13) + " 英文例句</div>"
          + c.en_examples.map((e) => '<div class="ex-line"><span class="ex-en">' + esc(e) + "</span></div>").join("") + "</div>" : "";
        const meta = (isRev && c.due_date) ? " · 上次到期 " + esc(String(c.due_date).slice(0, 10)) : "";
        app.innerHTML = '<div class="page-head"><div class="flex-between"><h1>' + icon("link", 20) + " 固定搭配</h1>"
          + '<button class="btn btn-ghost" id="phrExit">' + icon("x", 14) + " 退出</button></div>"
          + '<div class="sub">第 ' + (i + 1) + " / " + cards.length + " 组 · 复习 " + (d.due_in_plan || 0)
          + " · 新学 " + (d.new_in_plan || 0)
          + (d.remaining_due ? " · 另有 " + d.remaining_due + " 条到期未排入（明日继续）" : "") + meta + "</div></div>"
          + progressHtml
          + '<div class="card card-pad phrase-card mt14" id="phrCard">'
          + '<div class="flex-between" style="gap:6px;flex-wrap:wrap">' + evTag + stTag + catBadge + "</div>"
          + '<div id="phrFront"><div class="phr-word">' + esc(c.phrase) + '</div>'
          + '<div class="dim mt8">' + icon("eye", 14) + " 回想意思，点击翻面</div></div>"
          + '<div id="phrBack" style="display:none"><div class="phr-meaning">' + esc(c.meaning || "暂无释义") + "</div>"
          + (exs ? '<div class="phr-sec"><div class="phr-sec-t">' + icon("type", 13) + " 双语例句</div>" + exs + "</div>" : "")
          + enEx + usage + diff + syns
          + "</div></div>"
          + phraseRatingBtns();
        $("phrCard").onclick = () => {
          $("phrFront").style.display = "none";
          $("phrBack").style.display = "";
          $("phrActions").style.display = "flex";
        };
        $("phrExit").onclick = () => renderEntry();
        document.querySelectorAll("#phrActions .btn").forEach((b) => {
          b.onclick = () => answerPhrase(c, parseInt(b.dataset.r, 10));
        });
      };

      const answerPhrase = (c, rating) => {
        const btns = Array.from(document.querySelectorAll("#phrActions .btn"));
        if (btns.some((b) => b.disabled)) return;      // 防连点
        btns.forEach((b) => { b.disabled = true; });
        const rid = "phr-" + Date.now() + "-" + (++phrSeq);
        apiPost("/api/phrase/review", {
          phrase: c.phrase, rating: rating, request_id: rid, formal: c.is_formal !== false,
        }).then((r) => {
          if (r && r.error) { toast(r.error, "err"); btns.forEach((b) => { b.disabled = false; }); return; }
          const label = { 1: "忘了", 2: "很费力", 3: "正常想起", 4: "轻松" }[rating] || "";
          const when = (r && r.due_date) ? " · 下次 " + r.due_date : "";
          toast(label + when, rating >= 3 ? "ok" : "");
          i += 1;
          progressSave("phrase", { cards: cards, idx: i, date: todayStr });
          render();
        }).catch((e) => { toast(e.message, "err"); btns.forEach((b) => { b.disabled = false; }); });
      };

      const finishPhrase = (d, total) => {
        apiPost("/api/phrase/done").then(() => {
          progressClear("phrase");
        }).catch(() => {});
        const rev = (d.due_in_plan || 0), nw = (d.new_in_plan || 0);
        const totalP = d.total_phrases || 496;
        const doneP = Math.min(totalP, (d.learned || 0) + nw);
        const pctP = Math.round(doneP / Math.max(1, totalP) * 100);
        app.innerHTML = '<div class="page-head"><h1>' + icon("link", 20) + " 固定搭配</h1></div>"
          + '<div class="card card-pad mt14"><div class="flex-between fs12"><span>固定搭配总进度 <b>' + doneP + ' / ' + totalP + '</b></span><span>' + pctP + '%</span></div><div class="pbar gold mt8"><div style="width:' + pctP + '%"></div></div></div>'
          + '<div class="card card-pad mt14"><div class="ta-c">'
          + '<div class="q-ic tone-gold" style="margin:0 auto">' + icon("check", 24) + "</div>"
          + '<div class="q-t mt8">本批固定搭配完成</div>'
          + '<div class="q-s dim">共 ' + total + " 组 · 到期复习 " + rev + " · 新学 " + nw
          + (d.remaining_due ? " · 还有 " + d.remaining_due + " 条到期，明天继续" : "")
          + '</div><div class="flex gap8 mt14" style="justify-content:center;flex-wrap:wrap">'
          + '<button class="btn btn-primary" id="phrAll">' + icon("layers", 15) + " 全部短语回顾</button>"
          + '<button class="btn btn-ghost" id="phrMore">' + icon("link", 15) + " 再学一批</button>"
          + '<button class="btn btn-ghost" id="phrBack">' + icon("arrowR", 15) + " 返回背单词</button>"
          + "</div></div></div>";
        $("phrBack").onclick = () => renderEntry();
        $("phrMore").onclick = () => renderPhrase();
        $("phrAll").onclick = () => renderPhraseAll();
      };
      render();
    }).catch((e) => toast(e.message, "err"));
  }

  function renderPhraseEmpty(d) {
    const totalP = d.total_phrases || 496;
    const learnedP = d.learned || 0;
    const pctP = Math.round(learnedP / Math.max(1, totalP) * 100);
    app.innerHTML = '<div class="page-head"><h1>' + icon("link", 20) + " 固定搭配</h1></div>"
      + '<div class="card card-pad mt14"><div class="flex-between fs12"><span>固定搭配总进度 <b>' + learnedP + ' / ' + totalP + '</b></span><span>' + pctP + '% · 距考试 ' + (d.days_to_exam || 0) + ' 天</span></div><div class="pbar gold mt8"><div style="width:' + pctP + '%"></div></div></div>'
      + '<div class="card card-pad mt14"><div class="ta-c">'
      + '<div class="q-ic tone-blue" style="margin:0 auto">' + icon("clock", 24) + "</div>"
      + '<div class="q-t mt8">今天暂无到期复习</div>'
      + '<div class="q-s dim">已学 ' + (d.done_days || 0) + " 天 · 剩余新搭配 " + (d.new_remaining || 0) + " 条</div>"
      + '<div class="flex gap8 mt14" style="justify-content:center;flex-wrap:wrap">'
      + '<button class="btn btn-primary" id="phrAll2">' + icon("layers", 15) + " 全部短语回顾</button>"
      + '<button class="btn btn-ghost" id="phrMore2">' + icon("link", 15) + " 继续学新搭配</button>"
      + '<button class="btn btn-ghost" id="phrBack2">' + icon("arrowR", 15) + " 返回背单词</button>"
      + "</div></div></div>";
    $("phrBack2").onclick = () => renderEntry();
    $("phrMore2").onclick = () => renderPhrase();
    $("phrAll2").onclick = () => renderPhraseAll();
  }

  /* 全部短语回顾：额外练习，不改未到期 FSRS */
  function renderPhraseAll() {
    mode = "phrase";
    focusMode(true);
    document.body.classList.remove("study-studio-page");
    document.body.classList.add("study-focus-page");
    app.innerHTML = '<div class="page-head"><h1>' + icon("layers", 20) + ' 全部短语回顾</h1></div><div class="sk" style="height:200px"></div>';
    apiGet("/api/phrase/all").then((d) => {
      const items = (d && d.cards) || [];
      if (!items.length) { toast("暂无短语", ""); renderPhrase(); return; }
      const groups = {};
      items.forEach((c) => { (groups[c.cat || "未分类"] = groups[c.cat || "未分类"] || []).push(c); });
      app.innerHTML = '<div class="page-head"><div class="flex-between"><h1>' + icon("layers", 20) + " 全部短语回顾</h1>"
        + '<button class="btn btn-ghost" id="phrAllExit">' + icon("x", 14) + " 退出</button></div>"
        + '<div class="sub">共 ' + items.length + " 条 · 额外练习，不会改变到期时间</div></div>"
        + Object.keys(groups).map((k) =>
          '<div class="card card-pad mt10"><div class="phr-sec-t">' + esc(k) + " · " + groups[k].length + " 条</div>"
          + groups[k].map((c) =>
            '<div class="phr-row" style="align-items:flex-start"><b style="min-width:180px">' + esc(c.phrase) + "</b>"
            + '<span class="grow">' + esc(c.meaning || "—")
            + (c.due_date ? ' <span class="dim fs12">· 下次 ' + esc(c.due_date) + "</span>" : "") + "</span></div>").join("")
          + "</div>").join("");
      $("phrAllExit").onclick = () => renderPhrase();
    }).catch((e) => { toast(e.message, "err"); renderPhrase(); });
  }

  /* ---------- 一意多词训练(一天一次, 一个中文意思多个英文词) ---------- */
  function renderSynonym() {
    apiGet("/api/synonym/today").then((d) => {
      if (!d || d.done) { toast("今天的一意多词已完成，明天再来", ""); return; }
      const groups = d.groups || [];
      mode = "synonym";
      focusMode(true);
    document.body.classList.remove("study-studio-page");
    document.body.classList.add("study-focus-page");
      app.innerHTML = '<div class="page-head"><div class="flex-between"><h1>' + icon("layers", 20) + " 一意多词 · 一天一次</h1>"
        + '<button class="btn btn-ghost" id="synExit">' + icon("x", 14) + ' 退出</button></div></div>'
        + '<div class="sub">第 ' + d.cycle + ' 周期 · 一个中文意思多个英文词，由少到多、由简到难</div></div>'
        + '<div class="mt14">'
        + groups.map((g, i) =>
            '<div class="card card-pad syn-card">'
            + '<div class="flex-between"><span class="syn-sense">' + esc(g.sense) + '</span>'
            + '<span style="display:flex;gap:6px;align-items:center">'
            + (g.cls ? '<span class="pill ' + (g.cls === "A" ? "red" : g.cls === "B" ? "blue" : "") + '" style="padding:0 6px;font-size:10px">'
              + (g.cls === "A" ? "精背" : g.cls === "B" ? "熟读" : "泛读") + '</span>' : "")
            + '<span class="pill blue">' + g.count + ' 词</span></span></div>'
            + '<div class="fs12 dim" style="margin-top:6px">先自己回想这 ' + g.count + ' 个词，再翻出核对</div>'
            + '<div class="syn-words" id="synW' + i + '"></div>'
            + '<button class="btn btn-ghost syn-flip" data-i="' + i + '">' + icon("eye", 13) + ' 回想完，翻出核对</button>'
            + '</div>').join("")
        + '</div>'
        + '<button class="btn btn-primary btn-block mt14" id="synDone" style="display:none">' + icon("check", 15) + ' 完成今天的一意多词</button>';
      const flipped = new Set();
      document.querySelectorAll(".syn-flip").forEach((b) => {
        b.onclick = () => {
          const i = parseInt(b.dataset.i, 10);
          const g = groups[i];
          $("synW" + i).innerHTML = g.words.map((w) => {
            const mc = g.word_mc && g.word_mc[w];
            return '<span class="syn-word' + (mc ? ' mc-w-' + (mc === 'adj_v' ? 'adjv' : mc) : '') + '">' + esc(w) + '</span>';
          }).join("");
          b.style.display = "none";
          flipped.add(i);
          if (flipped.size >= groups.length) $("synDone").style.display = "";
        };
      });
      $("synDone").onclick = async () => {
        try {
          await apiPost("/api/synonym/done");
          toast("今日一意多词完成", "ok", 2200);
          renderCelebrate();      // 回完成页(保留背诵默写等按钮, 一意多词按钮因 done 消失)
        } catch (e) { toast(e.message, "err"); }
      };
      const _ex = $("synExit");
      if (_ex) _ex.onclick = () => { focusMode(false); renderCelebrate(); };
    }).catch(() => { toast("加载失败", "err"); });
  }
  /* ---------- 背诵默写（学完趁热打铁：看释义/例句 → 默写单词） ---------- */
  /* ---------- 错词重练（不背单词式：本组错/模糊词立即再来一轮，穿插重现直到掌握） ---------- */
  async function startWeak() {
    const ids = weakWords.slice();
    if (!ids.length) return;
    try {
      const d = await apiPost("/api/sessions/weak", { word_ids: ids });
      if (!d.cards.length) { toast("暂无可重练的词", "err"); return; }
      weakWords = []; exIdx = 0;
      // 重练错词：背诵默写保留主会话全量词（不能只剩重练的这几个）
      if (!allCards || !allCards.length) allCards = cards.slice();
      session = d; cards = d.cards; idx = 0;
      renderSession();
    } catch (e) { toast(e.message, "err"); }
  }
  function dictate(words) {
    /* 记忆友好顺序（绝对利于记忆）：
       1) 新词趁热先默（刚学过记忆最新鲜，成功率最高，建立心流）
       2) 复习词后默（更久远，放后段做更深提取巩固）
       3) 每组内部由易到难：短词先、长词后（默写越短越容易成功）
       4) 默错的词自动回炉：排到末尾隔几秒补考一次，当场纠错加固
    */
    const src = words
      .filter((c) => c.word || c.word_secret)
      .map((c) => (c.word ? c : Object.assign({}, c, { word: c.word_secret })));
    // 主键：新词严格在前（趁热打铁），复习词在后（间隔巩固）；
    // 组内次键：词长短→长（默写由易到难，先成功热身再攻难点）
    const list = src.slice().sort((a, b) => {
      if (!!a.is_new !== !!b.is_new) return a.is_new ? -1 : 1;
      const la = (a.word || "").length, lb = (b.word || "").length;
      return (la - lb) || (a.word || "").localeCompare(b.word || "");
    });
    let i = 0, correct = 0, streak = 0, best = 0, wrongWords = [], retried = new Set(), blindN = 0;
    function render() {
      blindN = 0;
      if (i >= list.length) { finishDictate(); return; }
      focusMode(true);
    document.body.classList.remove("study-studio-page");
    document.body.classList.add("study-focus-page");
      answering = false;
      const c = list[i];
      app.innerHTML =
        '<div class="session-bar">'
        + '<button class="btn btn-ghost" id="quitBtn">' + icon("chevL", 15) + "退出</button>"
        + '<div class="pbar grow gold"><div id="pFill" style="width:' + (i / list.length * 100) + '%"></div></div>'
        + '<span class="fs12 dim mono">默写 ' + (i + 1) + " / " + list.length + "</span>"
        + '<span class="streak-flame" id="streakFlame">' + icon("flame", 17) + '<span class="num">' + streak + "</span></span>"
        + "</div>"
        + '<div class="fc-stage spell-stage"><div class="card spell-card">'
        + '<div class="tac"><span class="pill gold">背诵默写</span>'
        + '<span class="pill ' + (c.is_new ? "green" : "blue") + '" style="margin-left:6px">'
        + (c.is_new ? "新词 · 趁热默" : "复习 · 巩固默") + "</span>"
        + (retried.has(c.word_id) ? ' <span class="pill red" style="margin-left:6px">补考</span>' : "") + "</div>"
        + '<div class="spell-phon">/' + esc(mainPhonetic(c.phonetic) || "…") + '/</div>'
        + '<div class="spell-mean">' + esc(c.meaning || "") + "</div>"
        + (c.example ? '<div class="spell-ex">' + coloredWords(c.example, c.example_roles) + "</div>" : "")
        + (c.example_cn ? '<div class="spell-cn">' + esc(c.example_cn) + "</div>" : "")
        + '<div class="btn-row mt16" style="justify-content:center">'
        + '<button class="btn btn-ghost" id="dListen">' + icon("volume", 15) + "听发音</button>"
        + '<button class="btn btn-ghost" id="dEx">' + icon("volume", 15) + "听例句</button>"
        + "</div>"
        + '<div class="dim fs12 tac mt4" style="opacity:.75">全盲默写：不给任何提示字母，大小写、连字符都要一致</div>'
        + '<div id="dBox"></div>'
        + '<button class="btn btn-primary btn-block mt12" id="dCheck">' + icon("check", 15) + "检查</button>"
        + '<div id="dFb"></div>'
        + "</div></div>";
      $("quitBtn").onclick = () => renderEntry();
      $("dListen").onclick = () => { playAudio("/api/speech/audio?word=" + encodeURIComponent(c.word), c.word); };
      $("dEx").onclick = () => { if (c.example) speak(c.example); };
      $("dCheck").onclick = check;
      // 全盲默写（2026-11 用户拍板）：不给任何提示字母，整词从零打出
      const box = $("dBox");
      box.innerHTML = letterBoxHtml(c.word, "dInput", "blind", c.multiclass);
      bindLetterBox("dInput", check);
      const di = $("dInput");
      di.focus();
    }
    function check() {
      if (answering) return;
      const c = list[i];
      const raw = ($("dInput") ? $("dInput").value : "").trim();
      if (!raw) { toast("先补上空位再检查呀", "gold"); return; }
      const box = $("dBox");
      const slots = box ? box.querySelectorAll(".lb:not(.pre)") : [];
      if (raw.length < slots.length) { toast("还有空位没补完", "gold"); return; }
      answering = true;
      const typed = spellEffective(c, raw);   // 半盲: 空位字母填回提示格重建全词
      // 严格判定（2026-11 用户拍板）：大小写、连字符、空格都必须一致，只去首尾空白
      const ok = String(typed).trim() === String(c.word).trim();
      if (ok) { correct++; streak++; best = Math.max(best, streak); sfx.play("correct"); }
      else {
        streak = 0; sfx.play("wrong");
        if (!retried.has(c.word_id)) {
          retried.add(c.word_id);
          list.push(c);          // 排到末尾补考一次：错→看答案→隔几秒再默
        } else {
          wrongWords.push(c);    // 补考仍错 → 才算真没记住
        }
      }
      // 字母格反馈: 对→全显绿; 错→揭开全部显示正确拼写并标错
      if (box) {
        const full = c.word;
        Array.prototype.forEach.call(box.querySelectorAll(".lb"), (s, idx) => {
          if (ok) { s.textContent = full[idx]; s.classList.add("ok"); }
          else { s.classList.remove("pre"); s.textContent = full[idx]; s.classList.add("bad"); }
        });
      }
      $("dFb").innerHTML =
        '<div class="fb-panel ' + (ok ? "good" : "bad") + '">'
        + '<div class="flex" style="font-weight:700">' + icon(ok ? "check" : "x", 15)
        + (ok ? " 默写正确！" : " 正确写法：<b>" + esc(c.word) + "</b>") + "</div>"
        + (c.meaning ? '<div class="fb-row dim">' + esc(c.meaning) + "</div>" : "")
        + "</div>";
      const di = $("dInput");
      if (di) di.disabled = true;
      i++;
      setTimeout(render, 900);
    }
    function finishDictate() {
      focusMode(false);
      sfx.play("complete");
      // 统计按「词」算：首错但补考对的 = 已掌握；补考仍错的才算没记住
      const mastered = src.length - wrongWords.length;
      const acc = src.length ? Math.round(mastered / src.length * 100) : 0;
      const dictMsg = acc >= 80
        ? (wrongWords.length ? "太稳了！补考也都过了，明天复习还会见到它们。" : "太稳了！明天复习还会见到它们。")
        : "没记住的已当场补考过——点「重默错词」再来一轮。";
      app.innerHTML =
        '<div class="card celebrate">'
        + '<div class="cel-badge" id="celBadge">' + icon("award", 38) + "</div>"
        + '<h2 style="font-size:22px">默写完成</h2>'
        + '<div class="mt20">' + ringSVG(acc, 130, "默写掌握率") + "</div>"
        + '<div class="grid grid-3 mt20">'
        + miniStat(mastered, "默写掌握") + miniStat(wrongWords.length, "还没记住") + miniStat(best, "最佳连胜")
        + "</div>"
        + '<div class="dim fs13 mt10">' + dictMsg + "</div>"
        + '<div class="btn-row mt26" style="justify-content:center">'
        + '<button class="btn btn-primary btn-lg" id="dAgain">' + icon("refresh", 16) + (acc >= 80 ? "再默一遍" : "重默错词") + "</button>"
        + '<button class="btn btn-ghost" id="dBack">' + icon("home", 15) + "回首页</button>"
        + "</div></div>";
      setTimeout(() => burstOn($("celBadge")), 250);
      $("dAgain").onclick = () => dictate(acc >= 80 ? src : wrongWords);
      $("dBack").onclick = () => location.href = "/";
    }
    render();
  }



  /* ---------- 热血打字 v3（借鉴「热血单词」轻肉鸽：闯关 + 无尽双模式） ---------- */
  /* 10 只手绘 SVG 怪物（扁平剪影 + 发光眼，形象与名字一一对应） */
  const MON_SVG = {
    slime: '<svg viewBox="0 0 100 100"><defs><linearGradient id="mgsl" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8be84a"/><stop offset="1" stop-color="#3f9302"/></linearGradient></defs><path d="M50 10C70 10 86 36 86 60 86 80 70 90 50 90 30 90 14 80 14 60 14 36 30 10 50 10Z" fill="url(#mgsl)" stroke="#2f6f02" stroke-width="3" stroke-linejoin="round"/><ellipse cx="35" cy="33" rx="7" ry="12" fill="#fff" opacity=".38" transform="rotate(-18 35 33)"/><circle cx="38" cy="54" r="8.5" fill="#fff"/><circle cx="62" cy="54" r="8.5" fill="#fff"/><circle cx="40" cy="56" r="4.2" fill="#12320a"/><circle cx="60" cy="56" r="4.2" fill="#12320a"/><path d="M41 70Q50 77 59 70" stroke="#12320a" stroke-width="3.2" fill="none" stroke-linecap="round"/></svg>',
    bat: '<svg viewBox="0 0 100 100"><defs><linearGradient id="mgbt" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#9fcdf0"/><stop offset="1" stop-color="#3f7fb5"/></linearGradient></defs><path d="M50 40C45 31 38 28 32 29L27 15C20 24 14 34 10 48 18 45 25 47 29 51 23 53 17 57 15 64 27 76 39 80 50 80 61 80 73 76 85 64 83 57 77 53 71 51 75 47 82 45 90 48 86 34 80 24 73 15L68 29C62 28 55 31 50 40Z" fill="url(#mgbt)" stroke="#2b5d86" stroke-width="3" stroke-linejoin="round"/><path d="M40 24L44 34 36 32Z" fill="#2b5d86"/><path d="M60 24L56 34 64 32Z" fill="#2b5d86"/><circle cx="42" cy="48" r="5" fill="#ff5151"/><circle cx="58" cy="48" r="5" fill="#ff5151"/><circle cx="42" cy="48" r="2" fill="#5c0f0f"/><circle cx="58" cy="48" r="2" fill="#5c0f0f"/><path d="M44 58L47 64 50 58Z" fill="#fff"/><path d="M51 58L54 64 57 58Z" fill="#fff"/></svg>',
    wolf: '<svg viewBox="0 0 100 100"><defs><linearGradient id="mgwf" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#aab8cf"/><stop offset="1" stop-color="#5c6b82"/></linearGradient></defs><path d="M28 12L40 26C44 23 56 23 60 26L72 12C75 25 74 35 69 43L79 53 68 57C66 70 59 79 50 79 41 79 34 70 32 57L21 53 31 43C26 35 25 25 28 12Z" fill="url(#mgwf)" stroke="#424e61" stroke-width="3" stroke-linejoin="round"/><path d="M40 45L36 52 43 51Z" fill="#f4b63f"/><path d="M60 45L64 52 57 51Z" fill="#f4b63f"/><path d="M43 59L57 59 50 69Z" fill="#2b3442"/><path d="M44 69L46 75 48 69Z" fill="#fff"/><path d="M52 69L54 75 56 69Z" fill="#fff"/></svg>',
    skeleton: '<svg viewBox="0 0 100 100"><defs><linearGradient id="mgsk" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f4f7fb"/><stop offset="1" stop-color="#b9c4d4"/></linearGradient></defs><path d="M50 12C69 12 80 28 80 45 80 57 74 65 67 69L67 81C67 85 64 87 60 87L40 87C36 87 33 85 33 81L33 69C26 65 20 57 20 45 20 28 31 12 50 12Z" fill="url(#mgsk)" stroke="#7c8aa0" stroke-width="3"/><ellipse cx="38" cy="44" rx="9" ry="11" fill="#141d2b"/><ellipse cx="62" cy="44" rx="9" ry="11" fill="#141d2b"/><circle cx="38" cy="44" r="2.5" fill="#ff5151"/><circle cx="62" cy="44" r="2.5" fill="#ff5151"/><path d="M50 54L45 63 55 63Z" fill="#141d2b"/><path d="M40 72L40 80M46 72 46 82M54 72 54 82M60 72 60 80" stroke="#7c8aa0" stroke-width="2.6" stroke-linecap="round"/></svg>',
    goblin: '<svg viewBox="0 0 100 100"><defs><linearGradient id="mggb" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f4c05a"/><stop offset="1" stop-color="#b87a16"/></linearGradient></defs><path d="M31 42L5 28 25 55Z" fill="url(#mggb)" stroke="#8a5c0e" stroke-width="3" stroke-linejoin="round"/><path d="M69 42L95 28 75 55Z" fill="url(#mggb)" stroke="#8a5c0e" stroke-width="3" stroke-linejoin="round"/><circle cx="50" cy="55" r="27" fill="url(#mggb)" stroke="#8a5c0e" stroke-width="3"/><circle cx="41" cy="50" r="7" fill="#fff"/><circle cx="59" cy="50" r="7" fill="#fff"/><circle cx="42" cy="51" r="3.5" fill="#2b1c05"/><circle cx="58" cy="51" r="3.5" fill="#2b1c05"/><path d="M38 64Q50 73 62 64" stroke="#2b1c05" stroke-width="3" fill="none" stroke-linecap="round"/><path d="M43 66L45 71 47 66Z" fill="#fff"/><path d="M53 66L55 71 57 66Z" fill="#fff"/></svg>',
    ghost: '<svg viewBox="0 0 100 100"><defs><linearGradient id="mggh" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#d8b4fe"/><stop offset="1" stop-color="#8b5cf6"/></linearGradient></defs><path d="M50 12C68 12 78 28 78 46L78 85 68 76 60 86 50 78 40 86 32 76 22 85 22 46C22 28 32 12 50 12Z" fill="url(#mggh)" stroke="#6d3fd1" stroke-width="3" stroke-linejoin="round"/><ellipse cx="40" cy="44" rx="6" ry="9" fill="#22103f"/><ellipse cx="60" cy="44" rx="6" ry="9" fill="#22103f"/><ellipse cx="50" cy="63" rx="5" ry="8" fill="#22103f"/></svg>',
    troll: '<svg viewBox="0 0 100 100"><defs><linearGradient id="mgtr" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8a9c66"/><stop offset="1" stop-color="#4a5735"/></linearGradient></defs><rect x="23" y="20" width="54" height="56" rx="15" fill="url(#mgtr)" stroke="#37411f" stroke-width="3"/><rect x="29" y="32" width="42" height="9" rx="4.5" fill="#37411f"/><circle cx="41" cy="49" r="4.5" fill="#ffd34d"/><circle cx="59" cy="49" r="4.5" fill="#ffd34d"/><rect x="42" y="56" width="16" height="9" rx="4" fill="#37411f" opacity=".55"/><path d="M37 76L40 66 44 76Z" fill="#fff" stroke="#37411f" stroke-width="2"/><path d="M56 76L60 66 63 76Z" fill="#fff" stroke="#37411f" stroke-width="2"/></svg>',
    orc: '<svg viewBox="0 0 100 100"><defs><linearGradient id="mgoc" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ff8585"/><stop offset="1" stop-color="#c23a3a"/></linearGradient></defs><path d="M50 16C70 16 81 32 81 52 81 72 68 84 50 84 32 84 19 72 19 52 19 32 30 16 50 16Z" fill="url(#mgoc)" stroke="#8f2424" stroke-width="3"/><path d="M32 38L44 43" stroke="#5c1414" stroke-width="4" stroke-linecap="round"/><path d="M68 38L56 43" stroke="#5c1414" stroke-width="4" stroke-linecap="round"/><circle cx="40" cy="49" r="4" fill="#2b0d0d"/><circle cx="60" cy="49" r="4" fill="#2b0d0d"/><ellipse cx="50" cy="62" rx="11" ry="8" fill="#8f2424"/><circle cx="46" cy="62" r="2.4" fill="#2b0d0d"/><circle cx="54" cy="62" r="2.4" fill="#2b0d0d"/><path d="M37 78L40 69 44 78Z" fill="#fff" stroke="#8f2424" stroke-width="2"/><path d="M56 78L60 69 63 78Z" fill="#fff" stroke="#8f2424" stroke-width="2"/></svg>',
    scorpion: '<svg viewBox="0 0 100 100"><defs><linearGradient id="mgsc" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f4c05a"/><stop offset="1" stop-color="#b8860b"/></linearGradient></defs><path d="M64 62C78 58 86 46 82 34 80 28 74 26 70 30" fill="none" stroke="#b8860b" stroke-width="7" stroke-linecap="round"/><path d="M70 30L63 19 77 24Z" fill="#8f6408"/><ellipse cx="46" cy="64" rx="23" ry="14" fill="url(#mgsc)" stroke="#8f6408" stroke-width="3"/><path d="M28 58C18 50 10 52 8 62 14 58 20 60 25 66Z" fill="url(#mgsc)" stroke="#8f6408" stroke-width="3" stroke-linejoin="round"/><path d="M30 74L26 82M40 77 38 85M52 77 54 85" stroke="#8f6408" stroke-width="3" stroke-linecap="round"/><circle cx="40" cy="58" r="3.2" fill="#2b1c05"/><circle cx="52" cy="58" r="3.2" fill="#2b1c05"/></svg>',
    dragon: '<svg viewBox="0 0 100 100"><defs><linearGradient id="mgdr" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ff7a5c"/><stop offset="1" stop-color="#a8321c"/></linearGradient></defs><path d="M35 28L26 8 46 22Z" fill="#7c2413"/><path d="M65 28L74 8 54 22Z" fill="#7c2413"/><path d="M50 20C68 20 81 36 81 55 81 74 67 86 50 86 33 86 19 74 19 55 19 36 32 20 50 20Z" fill="url(#mgdr)" stroke="#7c2413" stroke-width="3"/><path d="M34 42L46 46" stroke="#ffd34d" stroke-width="4.5" stroke-linecap="round"/><path d="M66 42L54 46" stroke="#ffd34d" stroke-width="4.5" stroke-linecap="round"/><ellipse cx="50" cy="62" rx="13" ry="9" fill="#7c2413"/><circle cx="45" cy="62" r="2.6" fill="#2b0d06"/><circle cx="55" cy="62" r="2.6" fill="#2b0d06"/><path d="M38 76L42 68 46 76Z" fill="#fff"/><path d="M54 76L58 68 62 76Z" fill="#fff"/><path d="M50 84C47 90 53 93 50 97" stroke="#ffb03a" stroke-width="4" fill="none" stroke-linecap="round"/></svg>',
  };
  const B_MONSTERS = [
    { name: "史莱姆", cls: "bm-slime", tag: "小怪", svg: MON_SVG.slime },
    { name: "蝙蝠怪", cls: "bm-bat", tag: "小怪", svg: MON_SVG.bat },
    { name: "野狼", cls: "bm-wolf", tag: "小怪", svg: MON_SVG.wolf },
    { name: "骷髅兵", cls: "bm-skeleton", tag: "小怪", svg: MON_SVG.skeleton },
    { name: "哥布林", cls: "bm-goblin", tag: "精英", svg: MON_SVG.goblin },
    { name: "幽灵", cls: "bm-ghost", tag: "精英", svg: MON_SVG.ghost },
    { name: "巨魔", cls: "bm-troll", tag: "精英", svg: MON_SVG.troll },
    { name: "兽人", cls: "bm-orc", tag: "精英", svg: MON_SVG.orc },
    { name: "毒蝎", cls: "bm-scorpion", tag: "精英", svg: MON_SVG.scorpion },
    { name: "BOSS · 巨龙", cls: "bm-dragon", tag: "BOSS", svg: MON_SVG.dragon },
  ];
  const B_BUFFS = {
    shield: { name: "护盾", ic: "shield", desc: "获得护盾，抵挡一次反击" },
    hot: { name: "连击热力", ic: "flame", desc: "后续得分 ×2（可叠加）" },
    iron: { name: "铁壁", ic: "heart", desc: "下一关起始 +1❤（上限 5）" },
    xray: { name: "音标透视", ic: "eye", desc: "显示音素拆解，拼写更有谱" },
    revive: { name: "复活", ic: "refresh", desc: "血槽空了自动满血复活一次" },
  };
  /* 美术资产映射（2026-11-28 阶段 4）
     有图则叠加显示；加载失败自动移除，露出既有内联 SVG（fallback）。
     新增栅格资产时只需填 src，无需改渲染逻辑。 */
  const BT_ART = {
    hero: "/static/assets/battle-art/hero-knight.svg",
    slime: "/static/assets/battle-art/slime-v2.svg",
    arena: "/static/assets/battle-art/arena-ember.svg",
  };
  function btArtImg(src, cls, extra) {
    if (!src) return "";
    return '<img class="' + cls + '" src="' + src + '" alt="" aria-hidden="true" loading="eager"'
      + (extra || "") + ' onerror="this.remove()">';
  }
  const CAMP_LEVELS = [
    { words: 5, boss: false, name: "史莱姆草原" },
    { words: 5, boss: false, name: "蝙蝠洞窟" },
    { words: 6, boss: true,  name: "哥布林头目" },
    { words: 6, boss: false, name: "幽魂森林" },
    { words: 6, boss: false, name: "巨魔山道" },
    { words: 7, boss: true,  name: "兽人酋长" },
    { words: 7, boss: false, name: "毒蝎沙丘" },
    { words: 7, boss: false, name: "冰霜洞穴" },
    { words: 8, boss: true,  name: "暗影魔王" },
    { words: 8, boss: false, name: "熔岩要塞" },
    { words: 8, boss: false, name: "龙息峡谷" },
    { words: 9, boss: true,  name: "终焉巨龙" },
  ];
  function loadCampaign() {
    let p = { unlocked: 1, stars: {}, best: {} };
    try { const v = JSON.parse(store.get("vfb_camp_" + deck, "{}") || "{}"); if (v && typeof v === "object") { p.unlocked = Math.max(1, v.unlocked || 1); p.stars = v.stars || {}; p.best = v.best || {}; } } catch (e) {}
    return p;
  }
  function saveCampaign(p) { store.set("vfb_camp_" + deck, JSON.stringify(p)); }
  function campStarRow(got) {
    let h = "";
    for (let k = 0; k < 3; k++) h += '<span class="' + (k < got ? "on" : "") + '">' + icon("star", 12) + "</span>";
    return h;
  }
  const BT_CHAPTERS = [
    { name: "第一章 · 灰烬边境", from: 1, to: 3, mood: "试炼从这里开始" },
    { name: "第二章 · 幽影林地", from: 4, to: 6, mood: "精英开始出没" },
    { name: "第三章 · 荒骨山脉", from: 7, to: 9, mood: "长词与陷阱" },
    { name: "第四章 · 龙息深处", from: 10, to: 12, mood: "终焉之战" },
  ];
  function renderCampaignMap(diff) {
    focusMode(true);
    document.body.classList.remove("study-studio-page");
    document.body.classList.add("study-focus-page");
    focusMode(false);
    battleReset();
    mode = "battle";
    battleListenRef = null;
    battleCfg = { mode: "campaign", diff: diff || "std" };
    const prog = loadCampaign();
    let totalScore = 0, totalStars = 0;
    for (let n = 1; n <= CAMP_LEVELS.length; n++) { totalScore += prog.best[n] || 0; totalStars += prog.stars[n] || 0; }
    let chaptersHtml = "";
    BT_CHAPTERS.forEach(function (ch) {
      let nodes = "";
      for (let n = ch.from; n <= ch.to; n++) {
        const lv = CAMP_LEVELS[n - 1];
        const done = n < prog.unlocked;
        const cur = n === prog.unlocked;
        const locked = n > prog.unlocked;
        const cls = (done ? " is-done" : "") + (cur ? " is-cur" : "") + (locked ? " is-locked" : "") + (lv.boss ? " is-boss" : "");
        const dot = locked ? icon("lock", 16) : lv.boss ? icon("trophy", 16) : done ? icon("check", 16) : icon("flag", 16);
        nodes +=
          '<div class="bt-node' + cls + '" data-n="' + n + '" role="button" tabindex="' + (locked ? "-1" : "0") + '"'
          + ' aria-label="第 ' + n + ' 关 ' + esc(lv.name) + (locked ? "（未解锁）" : "") + '">'
          + '<div class="bt-node-dot">' + (locked ? dot : dot) + "</div>"
          + '<div class="bt-node-body">'
          + '<div class="bt-node-name">' + esc(lv.name)
          + (lv.boss ? '<span class="bt-boss-tag">BOSS</span>' : "")
          + "</div>"
          + '<div class="bt-node-sub">'
          + '<span class="bt-words-tag">' + lv.words + " 词</span>"
          + '<span class="bt-node-stars" aria-label="星级 ' + (prog.stars[n] || 0) + '">' + campStarRow(prog.stars[n] || 0) + "</span>"
          + '<span>' + (prog.best[n] ? "最高 " + prog.best[n] + " 分" : (locked ? "通关第 " + (n - 1) + " 关解锁" : "点击开始战斗")) + "</span>"
          + "</div></div></div>";
      }
      chaptersHtml +=
        '<section class="bt-chapter">'
        + '<div class="bt-chapter-head"><span class="bt-chapter-name">' + esc(ch.name) + "</span>"
        + '<span class="bt-chapter-range">第 ' + ch.from + "–" + ch.to + " 关</span>"
        + '<span class="bt-chapter-range" style="margin-left:auto">' + esc(ch.mood) + "</span></div>"
        + '<div class="bt-nodes">' + nodes + "</div></section>";
    });
    app.innerHTML =
      '<div class="bt-page">'
      + '<div class="page-head"><div class="bt-eyebrow">Campaign</div><h1>闯关地图</h1>'
      + '<div class="sub">四章十二关，逐关变难。通关解锁下一关，按击杀率与剩余生命评星。</div></div>'
      + '<div class="bt-map-stats">'
      + '<div class="bt-map-stat"><span class="k">' + icon("trophy", 13) + "总得分</span><span class=\"v\">" + totalScore + "</span></div>"
      + '<div class="bt-map-stat"><span class="k">' + icon("star", 13) + "已集星</span><span class=\"v\">" + totalStars + " <span style=\"font-size:13px;color:var(--faint)\">/ " + (CAMP_LEVELS.length * 3) + "</span></span></div>"
      + '<div class="bt-map-stat"><span class="k">' + icon("flag", 13) + "进度</span><span class=\"v\">" + Math.min(prog.unlocked, CAMP_LEVELS.length) + ' <span style="font-size:13px;color:var(--faint)">/ ' + CAMP_LEVELS.length + "</span></span></div>"
      + "</div>"
      + chaptersHtml
      + '<div class="btn-row mt20" style="justify-content:center">'
      + '<button class="btn btn-ghost" id="bMode">' + icon("repeat", 15) + "换模式</button>"
      + '<button class="btn btn-ghost" id="bHome">' + icon("home", 15) + "回首页</button>"
      + "</div></div>";
    document.querySelectorAll(".bt-node").forEach(function (el) {
      el.onclick = () => {
        const n = parseInt(el.dataset.n, 10);
        const p = loadCampaign();
        if (n > p.unlocked) { toast("先通关第 " + (n - 1) + " 关", "gold"); return; }
        sfx.play("tap");
        startCampLevel(n);
      };
      el.onkeydown = (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); el.click(); } };
    });
    $("bMode").onclick = () => battleSetup();
    $("bHome").onclick = () => location.href = "/";
  }
  async function startCampLevel(n) {
    battleCfg = { mode: "campaign", diff: battleCfg.diff || "std", campLevel: n };
    await startBattleRun();
  }
  function finishCampLevel() {
    const s = battleS;
    if (!s || s.done) return; s.done = true;
    focusMode(false);
    battleListenRef = null;
    if (s.session && !s.finished) { try { apiPost("/api/sessions/" + s.session.session_id + "/finish"); s.finished = true; } catch (e) {} }
    const n = s.campLevel, lv = CAMP_LEVELS[n - 1];
    const total = s.cards.length || 1;
    const acc = Math.round(s.kills / total * 100);
    let stars = 0;
    if (s.hp > 0 && acc >= 70) stars = (acc >= 95 && s.hp >= s.maxHp) ? 3 : (acc >= 85 ? 2 : 1);
    const prog = loadCampaign();
    const prevBest = prog.best[n] || 0;
    const isNewBest = s.score > prevBest && s.score > 0;
    if (stars > 0) {
      prog.stars[n] = Math.max(prog.stars[n] || 0, stars);
      prog.best[n] = Math.max(prevBest, s.score);
      if (n >= prog.unlocked) prog.unlocked = Math.min(n + 1, CAMP_LEVELS.length);
    } else {
      prog.best[n] = Math.max(prevBest, s.score);
    }
    saveCampaign(prog);
    sfx.play(stars > 0 ? "victory" : "defeat");
    const starsHtml = [0, 1, 2].map(function (k) {
      return '<span class="' + (k < stars ? "on" : "") + '" style="color:' + (k < stars ? "var(--bt-gold)" : "color-mix(in srgb, var(--faint) 45%, transparent)") + ';animation:btFbIn 320ms ' + (k * 0.18) + 's both">' + icon("star", 40) + "</span>";
    }).join("");
    app.innerHTML =
      '<div class="bt-page"><div class="bt-result">'
      + '<div class="bt-result-hero' + (stars > 0 ? "" : " is-fail") + '">'
      + '<div class="bt-rank bt-rank--' + (stars >= 3 ? "s" : stars === 2 ? "a" : "b") + '" id="campStars" style="width:76px;height:76px;font-size:24px">' + (stars > 0 ? stars + "★" : "—") + "</div>"
      + '<div><div class="bt-eyebrow">' + esc(lv.name) + (lv.boss ? " · BOSS" : "") + "</div>"
      + '<div class="bt-result-title">' + (stars > 0 ? "第 " + n + " 关通关" : "差一点，再来一次") + "</div>"
      + '<div class="bt-result-sub">击杀率 ' + acc + "% · 剩余生命 " + s.hp + " / " + s.maxHp
      + (isNewBest ? '<span class="bt-newbest">' + icon("trophy", 12) + "新纪录</span>" : (prog.best[n] ? " · 本关最高 " + prog.best[n] : "")) + "</div></div></div>"
      + '<div class="bt-stats">'
      + '<div class="bt-stat"><div class="v" id="campScore">0</div><div class="k">本关得分</div></div>'
      + '<div class="bt-stat"><div class="v">' + s.best + '</div><div class="k">最高连击</div></div>'
      + '<div class="bt-stat"><div class="v">' + stars + ' / 3</div><div class="k">星级</div></div>'
      + "</div>"
      + '<div style="display:flex;justify-content:center;margin-top:14px">' + ringSVG(acc, 120, "击杀率") + "</div>"
      + '<div class="bt-result-actions">'
      + (stars > 0 && n < CAMP_LEVELS.length ? '<button class="btn btn-primary btn-lg" id="cNext">' + icon("chevR", 16) + "下一关</button>" : "")
      + '<button class="btn btn-blue btn-lg" id="cAgain">' + icon("refresh", 16) + (stars > 0 ? "重打本关" : "再试一次") + "</button>"
      + '<button class="btn btn-ghost btn-lg" id="cMap">' + icon("grid", 15) + "回地图</button>"
      + "</div></div></div>";
    setTimeout(function () { const el = $("campStars"); if (el) burstOn(el); }, 300);
    const scoreEl = $("campScore");
    if (scoreEl) countUp(scoreEl, s.score, 900);
    if ($("cNext")) $("cNext").onclick = () => startCampLevel(n + 1);
    $("cAgain").onclick = () => startCampLevel(n);
    $("cMap").onclick = () => renderCampaignMap(s.diff);
    battleS = null;
  }

  let battleCfg = null;    // {mode:"campaign"|"endless", diff:"std"|"easy"}
  let battleS = null;      // 当前一局的状态
  function battleReset() { battleS = null; }
  function battleSetup() {
    document.body.classList.remove("study-studio-page");
    document.body.classList.add("study-focus-page");
    focusMode(false);
    battleReset();
    mode = "battle";
    battleListenRef = null;
    let diff = "std";
    const pick = (m, d) => {
      if (m === "campaign") { renderCampaignMap(d); return; }
      battleCfg = { mode: m, diff: d };
      startBattleRun();
    };
    app.innerHTML =
      '<div class="bt-page">'
      + '<div class="page-head"><div class="bt-eyebrow">Trial of Words</div><h1>热血打字</h1>'
      + '<div class="sub">拼对一个词，斩杀一只怪。闯关拿星、无尽冲分，过关选增益，最后一战是巨龙。</div></div>'
      + '<div class="bt-modes">'
      + '<div class="bt-mode bt-mode--campaign" id="bCamp" role="button" tabindex="0" aria-label="闯关模式：关卡地图">'
      + '<div class="bt-mode-art">' + icon("flag", 46) + '</div>'
      + '<div><div class="bt-mode-title">闯关 · 关卡地图</div>'
      + '<div class="bt-mode-sub">12 个关卡节点，逐关变难。通关解锁下一关，按击杀率与剩余血量评 1–3 星。</div></div>'
      + '<div class="bt-mode-meta"><span class="bt-words-tag">12 关</span><span class="bt-words-tag">5–9 词/关</span><span class="bt-words-tag">3 场 BOSS</span></div>'
      + '<div class="bt-mode-cta"><span>进入地图</span><span class="bt-arrow">' + icon("chevR", 16) + '</span></div>'
      + "</div>"
      + '<div class="bt-mode bt-mode--endless" id="bEndless" role="button" tabindex="0" aria-label="无尽模式：波浪挑战">'
      + '<div class="bt-mode-art">' + icon("infinity", 46) + '</div>'
      + '<div><div class="bt-mode-title">无尽 · 波浪挑战</div>'
      + '<div class="bt-mode-sub">一波接一波，每波词数递增（5→12），每 3 波一只 BOSS，清空词库才算真正通关。</div></div>'
      + '<div class="bt-mode-meta"><span class="bt-words-tag">无上限</span><span class="bt-words-tag">每波选增益</span><span class="bt-words-tag">冲最高分</span></div>'
      + '<div class="bt-mode-cta"><span>开始第一波</span><span class="bt-arrow">' + icon("chevR", 16) + '</span></div>'
      + "</div>"
      + "</div>"
      + '<div class="card card-pad mt16"><div class="card-title">' + icon("target", 16) + " 试炼难度</div>"
      + '<div class="bt-diff">'
      + '<button class="bt-diff-opt" id="bDiffStd" aria-pressed="true"><b>标准 · 3 ❤</b><span>拼错即被反击掉血，没有多余容错。</span></button>'
      + '<button class="bt-diff-opt" id="bDiffEasy" aria-pressed="false"><b>简单 · 5 ❤ + 音标透视</b><span>多两颗心，常驻音素拆解，适合第一次上手。</span></button>'
      + "</div></div>"
      + '<div class="dim fs13 mt12">' + icon("bulb", 14) + " 拼错会被反击掉血，连对 3 个自动获得护盾；词库学完会自动结算，不会卡死。</div>"
      + "</div>";
    const paintDiff = () => {
      $("bDiffStd").setAttribute("aria-pressed", diff === "std" ? "true" : "false");
      $("bDiffEasy").setAttribute("aria-pressed", diff === "easy" ? "true" : "false");
    };
    $("bDiffStd").onclick = () => { diff = "std"; paintDiff(); sfx.play("tap"); };
    $("bDiffEasy").onclick = () => { diff = "easy"; paintDiff(); sfx.play("tap"); };
    $("bCamp").onclick = () => pick("campaign", diff);
    $("bEndless").onclick = () => pick("endless", diff);
    paintDiff();
  }
  async function startBattleRun() {
    const cfg = battleCfg;
    if (cfg.mode === "campaign" && !cfg.campLevel) { renderCampaignMap(cfg.diff || "std"); return; }
    const single = cfg.mode === "campaign" && cfg.campLevel;
    battleS = {
      cfg: cfg, mode: cfg.mode, level: 0,
      campLevel: single ? cfg.campLevel : null,
      campBoss: single ? CAMP_LEVELS[cfg.campLevel - 1].boss : false,
      campName: single ? CAMP_LEVELS[cfg.campLevel - 1].name : "",
      levels: single ? [CAMP_LEVELS[cfg.campLevel - 1].words] : [],
      session: null, cards: [], i: 0, totalCards: 0,
      hp: 0, maxHp: cfg.diff === "easy" ? 5 : 3,
      score: 0, combo: 0, best: 0, kills: 0,
      buffs: [], shield: false, hot: false, xray: cfg.diff === "easy", iron: false, revive: false,
      wrong: [], over: false, done: false, finished: false, waves: 0,
    };
    battleListenRef = null;
    await startBattleLevel(0);
  }
  async function startBattleLevel(lv) {
    const s = battleS;
    if (!s || s.done) return;
    if (lv > 0 && s.iron) { s.maxHp = Math.min(5, s.maxHp + 1); s.iron = false; }
    if (!s.campLevel && s.mode === "campaign" && lv >= 3) { finishBattleRun(true); return; }
    try {
      const d = await apiPost("/api/sessions/start", {
        deck_key: deck, session_type: "spelling",
        campaign_level: s.campLevel || undefined,
        endless_wave: s.mode === "endless" ? lv : undefined,
      });
      if (!d.cards.length) { toast("这个词库已经学完啦", "gold"); if (s.campLevel) finishCampLevel(); else finishBattleRun(true); return; }
      s.session = d;
      s.cards = d.cards.slice(0, s.campLevel ? CAMP_LEVELS[s.campLevel - 1].words : battleStageWords(lv));
      s.totalCards += s.cards.length;
      s.level = lv; s.i = 0; s.hp = s.maxHp; s.shield = false;
      renderBattleLevel();
    } catch (e) { toast(e.message, "err"); }
  }
  function battleMon(idx) { return B_MONSTERS[Math.min(idx, B_MONSTERS.length - 1)]; }
  function battleStageWords(lv) {
    const s = battleS;
    if (!s) return 5;
    return s.mode === "endless" ? Math.min(5 + lv, 12) : ([5, 7, 8][lv] || 5);
  }
  function battleCurrentMon(s) {
    if (!s) return B_MONSTERS[0];
    if (s.campLevel) {
      if (s.campBoss && s.i === s.cards.length - 1) return B_MONSTERS[9];
      return B_MONSTERS[(s.campLevel - 1 + s.i) % 9];
    }
    return battleMon(s.i + s.level * 3);
  }
  function renderBattleLevel() {
    document.body.classList.remove("study-studio-page");
    document.body.classList.add("study-focus-page");
    const s = battleS;
    if (!s || s.done || s.over) return;
    focusMode(true);
    document.body.classList.remove("study-studio-page");
    document.body.classList.add("study-focus-page");
    if (s.i >= s.cards.length) { clearBattleLevel(); return; }
    answering = false;
    const c = s.cards[s.i], m = battleCurrentMon(s);
    const isBoss = s.campLevel ? (s.campBoss && s.i === s.cards.length - 1) : ((s.mode === "campaign" ? s.level >= 2 : (s.level + 1) % 3 === 0) && s.i === s.cards.length - 1);
    const lvTag = s.campLevel
      ? (isBoss ? "BOSS 关 · " + s.campName : "第 " + s.campLevel + " 关 · " + s.campName)
      : s.mode === "endless"
        ? (isBoss ? "BOSS 波 · 决战巨龙" : "第 " + (s.level + 1) + " 波 · 怪物浪潮")
        : (s.level === 0 ? "第 1 关 · 小怪来袭" : s.level === 1 ? "第 2 关 · 精英出没" : "BOSS 关 · 决战巨龙");
    let heartsHtml = "";
    for (let k = 0; k < s.maxHp; k++) heartsHtml += '<span class="bt-heart' + (k < s.hp ? "" : " lost") + '">' + icon("heart", 14) + "</span>";
    const showArenaArt = !!(BT_ART.arena && (s.campLevel ? s.campLevel <= 3 : (s.mode === "endless" && s.level === 0)));
    app.innerHTML =
      '<div class="bt-page bt-shell">'
      + '<div class="bt-hud">'
      + '<button class="bt-hud-quit" id="quitBtn">' + icon("chevL", 14) + " 退出</button>"
      + '<span class="bt-hearts" aria-label="生命 ' + s.hp + " / " + s.maxHp + '">' + heartsHtml + "</span>"
      + '<div class="bt-hud-progress"><i id="pFill" style="width:' + (s.i / s.cards.length * 100) + '%"></i></div>'
      + '<span class="bt-hud-seg">' + (s.campLevel ? "第 " + s.campLevel + " 关" : (s.mode === "endless" ? "第 " + (s.level + 1) + " 波" : "第 " + (s.level + 1) + " 关"))
      + ' <b>' + (s.i + 1) + "<span style=\"font-size:11px;color:var(--faint)\"> / " + s.cards.length + "</span></b></span>"
      + '<span class="bt-hud-seg is-score">得分 <b>' + s.score + "</b></span>"
      + '<span class="bt-hud-seg"><span class="bt-combo' + (s.combo >= 2 ? " is-lit" : "") + (s.combo >= 4 ? " is-hot" : "") + '">' + icon("flame", 14) + " <b>" + s.combo + "</b></span></span>"
      + "</div>"
      + '<div class="bt-buffs">' + battleBuffsHtml(s) + "</div>"
      + '<div class="bt-stage' + (isBoss ? " is-boss" : "") + (showArenaArt ? " has-arena-art" : "") + '" id="bArena">'
      + (showArenaArt ? btArtImg(BT_ART.arena, "bt-arena-bg") : "")
      + '<span class="bt-crack" aria-hidden="true"></span>'
      + '<div class="bt-hero">'
      + '<div class="bt-hero-badge" id="bHero">' + icon("swords", 26)
      + (BT_ART.hero ? btArtImg(BT_ART.hero, "bt-hero-art") : "") + "</div>"
      + '<div class="bt-hero-name">挑战者</div>'
      + "</div>"
      + '<div class="bt-vs' + (isBoss ? " is-boss" : "") + '">' + (isBoss ? "BOSS" : "VS") + "</div>"
      + '<div class="bt-mon-wrap">'
      + '<div class="bt-mon ' + m.cls + (isBoss ? " is-boss" : "") + '" id="bMon">' + m.svg
      + (m.cls === "bm-slime" && BT_ART.slime ? btArtImg(BT_ART.slime, "bt-mon-art") : "")
      + "</div>"
      + '<div class="bt-mon-name">' + esc(m.name)
      + (isBoss ? "" : '<span class="bt-mon-tag' + (m.tag === "精英" ? " is-elite" : "") + '">' + m.tag + "</span>")
      + "</div></div></div>"
      + '<div class="bt-console">'
      + '<div class="bt-console-head">'
      + '<span class="bt-level-tag' + (isBoss ? " is-boss" : "") + '">' + icon(isBoss ? "trophy" : "flag", 13) + " " + lvTag + "</span>"
      + '<span class="bt-console-aux">'
      + '<button class="bt-aux" id="bListen">' + icon("volume", 13) + " 听发音</button>"
      + '<button class="bt-aux" id="bHint">' + icon("bulb", 13) + " 记忆法</button>"
      + "</span></div>"
      + '<div class="bt-word">'
      + '<div class="bt-phon">/' + esc(mainPhonetic(c.phonetic) || "…") + "/</div>"
      + '<div class="bt-mean">' + esc(c.meaning || "") + "</div>"
      + (s.xray ? '<div class="bt-xray">' + (c.phonemes && c.phonemes.length ? c.phonemes.map((p) => "<span>/" + esc(p.ipa) + "/</span>").join("") : "<span>/…/</span>") + "</div>" : "")
      + "</div>"
      + '<div class="bt-input-row">'
      + '<div id="bBox" class="bt-cells-host"></div>'
      + '<button class="bt-attack" id="bAttack">' + icon("zap", 17) + "攻击</button>"
      + "</div>"
      + '<div id="bFb" class="bt-fb" aria-live="polite"></div>'
      + '<div class="bt-kbd-hint">在框里输入单词后 <kbd>回车</kbd> 攻击</div>'
      + "</div></div>";
    s.listen = () => {
      const cc = s.cards[s.i];
      if (!cc) return;
      playAudio(cc.audio_url, cc.word_secret || cc.word);
    };
    warmTts([c.word_secret, c.example]);
    battleListenRef = s.listen;
    $("quitBtn").onclick = () => { battleListenRef = null; if (s.campLevel) renderCampaignMap(s.diff); else renderEntry(); };
    $("bListen").onclick = s.listen;
    $("bHint").onclick = () => { $("bFb").innerHTML = '<div class="fb-panel mt8">' + icon("bulb", 13) + " 记忆法：" + esc(c.mnemonic || "再看一眼释义，观察拼写规律") + "</div>"; };
    $("bAttack").onclick = battleAttack;
    const bbx = $("bBox");
    if (bbx) bbx.innerHTML = letterBoxHtml(c.word_secret || c.word, "bInput", "blind");
    bindLetterBox("bInput", () => battleAttack());
    cardShownAt = performance.now();
    // 每张卡都自动读单词（百分百落实，原来只有第一关第一词读）
    setTimeout(s.listen, 400);
    if (isBoss) setTimeout(() => sfx.play("boss"), 500);
  }
  function battlePaintHearts(s) {
    const box = document.querySelector(".bt-hud .bt-hearts");
    if (!box || !s) return;
    let h = "";
    for (let k = 0; k < s.maxHp; k++) h += '<span class="bt-heart' + (k < s.hp ? "" : " lost") + '">' + icon("heart", 14) + "</span>";
    box.innerHTML = h;
    box.setAttribute("aria-label", "生命 " + s.hp + " / " + s.maxHp);
  }
  function battlePaintScore(s) {
    const sc = document.querySelector(".bt-hud-seg.is-score b");
    if (sc) sc.textContent = String(s.score);
    const cb = document.querySelector(".bt-combo");
    if (cb) {
      const num = cb.querySelector("b");
      if (num) num.textContent = String(s.combo);
      cb.classList.toggle("is-lit", s.combo >= 2);
      cb.classList.toggle("is-hot", s.combo >= 4);
    }
  }
  function battleBuffsHtml(s) {
    let chips = "";
    if (s.shield) chips += '<span class="bt-buff bt-buff--shield">' + icon("shield", 12) + "护盾 · 挡一次反击</span>";
    if (s.hot || s.combo >= 4) chips += '<span class="bt-buff bt-buff--hot">' + icon("flame", 12) + "连击热力 ×2</span>";
    if (s.xray) chips += '<span class="bt-buff bt-buff--xray">' + icon("eye", 12) + "音标透视 · 拆解音素</span>";
    if (s.iron) chips += '<span class="bt-buff bt-buff--iron">' + icon("heart", 12) + "铁壁 · 下关 +1❤</span>";
    if (s.revive) chips += '<span class="bt-buff bt-buff--revive">' + icon("refresh", 12) + "复活 · 1 次</span>";
    return chips;
  }
  async function battleAttack() {
    const s = battleS;
    if (!s || answering || s.over || s.done) return;
    const c = s.cards[s.i];
    const typed = $("bInput").value.trim();
    if (!typed) { toast("先敲一个单词再攻击呀", "gold"); return; }
    answering = true;
    const rt = Math.round(performance.now() - cardShownAt);
    try {
      const r = await apiPost("/api/sessions/" + s.session.session_id + "/answer",
        { word_id: c.word_id, quality: 3, response_time_ms: rt, spelling: typed });
      const arena = $("bArena"), monEl = $("bMon"), hero = $("bHero");
      if (r.correct) {
        s.combo++; s.best = Math.max(s.best, s.combo);
        const mult = (s.hot || s.combo >= 4) ? 2 : 1;
        const gain = (10 + s.combo * 5) * mult;
        s.score += gain; s.kills++;
        if (s.combo === 3 && !s.shield) s.shield = true;
        sfx.play("hit"); sfx.play(s.combo >= 3 ? "kill" : "correct");
        if (hero) { hero.classList.remove("swing"); void hero.offsetWidth; hero.classList.add("swing"); }
        if (monEl) { monEl.classList.add("is-hit"); setTimeout(() => { if (monEl) monEl.classList.add("is-dead"); }, 240); }
        battleFloatDmg(arena, "+" + gain, "good");
        $("bFb").innerHTML =
          '<div class="bt-fb-panel is-good">'
          + '<div class="bt-fb-head">' + icon("check", 15) + " 命中 · 击杀 " + esc(battleCurrentMon(s).name)
          + " +" + gain + " 分</div>"
          + '<div class="bt-fb-row">正确写法：<b>' + esc(r.word || c.word || "") + "</b></div>"
          + (s.combo === 3 ? '<div class="bt-fb-row">3 连击 → 获得护盾（挡一次反击）</div>' : "")
          + (mult > 1 ? '<div class="bt-fb-row">连击热力生效：得分 ×2</div>' : "")
          + "</div>";
      } else {
        s.combo = 0;
        s.wrong.push(Object.assign({}, c, { word: r.word || "" }));
        let hurt = true;
        if (s.shield) { s.shield = false; hurt = false; sfx.play("shield"); }
        else { s.hp--; sfx.play("hurt"); battlePaintHearts(s); }
        if (arena) { arena.classList.remove("is-hit"); void arena.offsetWidth; arena.classList.add("is-hit"); }
        if (monEl) monEl.classList.add("is-counter");
        battleFloatDmg(arena, hurt ? "-1" : "格挡", hurt ? "bad" : "shield");
        $("bFb").innerHTML =
          '<div class="bt-fb-panel is-bad">'
          + '<div class="bt-fb-head">' + icon("x", 15)
          + (hurt ? " 被反击 · 生命 -1" : " 护盾挡下反击") + "</div>"
          + '<div class="bt-fb-row">正确写法：<b>' + esc(r.word || c.word || "") + "</b> · " + esc(r.meaning || c.meaning || "") + "</div>"
          + "</div>";
      }
      $("bInput").disabled = true;
      battlePaintScore(s);
      const bfBox = document.querySelector(".bt-buffs");
      if (bfBox) bfBox.innerHTML = battleBuffsHtml(s);
      if (s.hp <= 0) {
        if (s.revive) { s.revive = false; s.hp = s.maxHp; battlePaintHearts(s); sfx.play("buff"); toast("满血复活！再战一次", "ok"); }
        else { s.over = true; setTimeout(() => finishBattleRun(false), 1000); return; }
      }
      s.i++;
      if (r.session_done || s.i >= s.cards.length) { setTimeout(clearBattleLevel, 900); return; }
      setTimeout(renderBattleLevel, 950);
    } catch (e) { toast(e.message, "err"); answering = false; }
  }
  function battleFloatDmg(arena, txt, kind) {
    if (!arena) return;
    const el = document.createElement("div");
    el.className = "bt-dmg" + (kind === "good" ? " is-good" : kind === "bad" ? " is-bad" : " is-shield");
    el.textContent = txt;
    arena.appendChild(el);
    setTimeout(() => el.remove(), 900);
  }
  function clearBattleLevel() {
    const s = battleS;
    if (!s || s.done || s.over) return;
    if (s.session && !s.finished) { try { apiPost("/api/sessions/" + s.session.session_id + "/finish"); s.finished = true; } catch (e) {} }
    if (s.campLevel) { finishCampLevel(); return; }
    const isLast = s.mode === "campaign" && s.level >= 2;
    if (isLast) { finishBattleRun(true); return; }
    if (s.mode === "endless") s.waves++;
    battleBuffPick(s.level + 1);
  }
  function battleBuffPick(nextLv) {
    const s = battleS;
    if (!s) return;
    sfx.play("buff");
    const pool = ["shield", "hot", "iron", "xray", "revive"].filter(function (b) { return s.buffs.indexOf(b) < 0; });
    const arr = pool.slice();
    for (let j = arr.length - 1; j > 0; j--) { const k = Math.floor(Math.random() * (j + 1)); const t = arr[j]; arr[j] = arr[k]; arr[k] = t; }
    const opts = arr.slice(0, 2);
    const clearTitle = s.mode === "endless" ? "第 " + (s.level + 1) + " 波清剿" : "第 " + (s.level + 1) + " 关通关";
    app.innerHTML =
      '<div class="bt-page"><div class="bt-buff-screen">'
      + '<div class="bt-eyebrow">' + clearTitle + "</div>"
      + '<div class="bt-buff-title">' + (opts.length ? "选择一个增益" : "增益已满") + "</div>"
      + '<div class="bt-buff-sub">' + (opts.length ? "增益只在本局生效，进入下一关后继续叠加。" : "本局五种增益都拿到了，直接进入下一关。") + "</div>"
      + (opts.length
        ? '<div class="bt-buff-grid">' + opts.map(function (b) {
            return '<div class="bt-buff-card" data-b="' + b + '" role="button" tabindex="0" aria-label="选择增益 ' + esc(B_BUFFS[b].name) + '">'
              + '<div class="bt-buff-ic">' + icon(B_BUFFS[b].ic, 22) + "</div>"
              + '<div class="bt-buff-name">' + esc(B_BUFFS[b].name) + "</div>"
              + '<div class="bt-buff-desc">' + esc(B_BUFFS[b].desc) + "</div>"
              + '<div class="bt-buff-pick"><span>选择</span>' + icon("chevR", 15) + "</div>"
              + "</div>";
          }).join("") + "</div>"
        : '<div class="bt-result-actions"><button class="btn btn-primary btn-lg" id="bNoBuff">继续挑战</button></div>')
      + "</div></div>";
    if (!opts.length) {
      $("bNoBuff").onclick = () => { sfx.play("tap"); startBattleLevel(nextLv); };
      return;
    }
    document.querySelectorAll(".bt-buff-card").forEach(function (el) {
      const choose = () => {
        const b = el.dataset.b;
        s.buffs.push(b);
        if (b === "shield") s.shield = true;
        else if (b === "hot") s.hot = true;
        else if (b === "iron") s.iron = true;
        else if (b === "xray") s.xray = true;
        else if (b === "revive") s.revive = true;
        sfx.play("buff");
        startBattleLevel(nextLv);
      };
      el.onclick = choose;
      el.onkeydown = (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); choose(); } };
    });
  }
  async function finishBattleRun(victory) {
    const s = battleS;
    if (!s || s.done) return; s.done = true;
    focusMode(false);
    battleListenRef = null;
    if (s.session && !s.finished) { try { await apiPost("/api/sessions/" + s.session.session_id + "/finish"); s.finished = true; } catch (e) {} }
    const totalCards = s.totalCards || 1;
    const acc = Math.round(s.kills / totalCards * 100);
    const rank = s.mode === "endless"
      ? (acc >= 90 && s.waves >= 5 ? "S" : acc >= 85 || s.waves >= 4 ? "A" : acc >= 70 || s.waves >= 2 ? "B" : "C")
      : (victory ? (acc >= 95 && s.hp >= s.maxHp ? "S" : acc >= 85 ? "A" : acc >= 70 ? "B" : "C") : "C");
    const rankName = { S: "传说", A: "精英", B: "熟练", C: "新手上路" }[rank];
    const bestKey = s.mode === "endless" ? "vfb_bestend_" + deck : "vfb_best_" + deck;
    const oldBest = parseInt(store.get(bestKey, "0"), 10) || 0;
    const newBest = Math.max(oldBest, s.score);
    store.set(bestKey, String(newBest));
    const isNewBest = s.score > oldBest && s.score > 0;
    sfx.play(victory ? "victory" : "defeat");
    const rk = String(rank).toLowerCase();
    app.innerHTML =
      '<div class="bt-page"><div class="bt-result">'
      + '<div class="bt-result-hero' + (victory ? "" : " is-fail") + '">'
      + '<div class="bt-rank bt-rank--' + rk + '" id="celBadge" aria-label="评级 ' + rank + '">' + esc(rank) + "</div>"
      + '<div><div class="bt-eyebrow">' + esc(rankName) + "</div>"
      + '<div class="bt-result-title">' + (s.mode === "endless"
          ? (victory ? "词库清空 · 无尽通关" : "止步第 " + (s.level + 1) + " 波")
          : (victory ? "讨伐成功" : "血槽空了"))
      + (isNewBest ? '<span class="bt-newbest">' + icon("trophy", 12) + "新纪录</span>" : "") + "</div>"
      + '<div class="bt-result-sub">' + (s.mode === "endless"
          ? (victory ? "击败 " + s.kills + " 个怪物，词库被你清空。" : "清剿 " + s.waves + " 波 · 击杀 " + s.kills + " 个怪物，错词已记下。")
          : (victory ? "击败 " + s.kills + " 个怪物，三关全通。" : "错词已记下，可以只打错词再来。")) + "</div></div></div>"
      + '<div class="bt-stats mt16">'
      + '<div class="bt-stat"><div class="v">' + s.score + '</div><div class="k">得分</div></div>'
      + '<div class="bt-stat"><div class="v">' + s.best + '</div><div class="k">最高连击</div></div>'
      + '<div class="bt-stat"><div class="v">' + s.kills + '</div><div class="k">击杀</div></div>'
      + "</div>"
      + '<div style="display:flex;justify-content:center;margin-top:14px">' + ringSVG(acc, 120, "击杀率") + "</div>"
      + (s.buffs.length ? '<div class="dim fs12 mt10" style="text-align:center">本局增益：' + s.buffs.map(function (b) { return B_BUFFS[b] ? esc(B_BUFFS[b].name) : ""; }).join(" · ") + "</div>" : "")
      + '<div class="dim fs12 mt6" style="text-align:center">' + (s.mode === "endless" ? "无尽最高分" : "本词库最高分") + '：<b class="num">' + newBest + "</b></div>"
      + '<div class="bt-result-actions">'
      + '<button class="btn btn-primary btn-lg" id="bAgain">' + icon("refresh", 16) + (s.mode === "endless" ? "再来无尽" : "再战一轮") + "</button>"
      + (s.wrong.length ? '<button class="btn btn-blue" id="bWrong">' + icon("pencil", 15) + "只打错词（" + s.wrong.length + "）</button>" : "")
      + '<button class="btn btn-ghost" id="bMode">' + icon("repeat", 15) + "换模式</button>"
      + '<button class="btn btn-ghost" id="bHome">' + icon("home", 15) + "回首页</button>"
      + "</div></div></div>";
    setTimeout(() => burstOn($("celBadge")), 250);
    $("bAgain").onclick = () => startBattleRun();
    $("bMode").onclick = () => battleSetup();
    if (s.wrong.length) $("bWrong").onclick = () => dictate(s.wrong);
    $("bHome").onclick = () => location.href = "/";
    battleS = null;
  }
  function renderBattle() {
    if (!battleCfg) {
      if (battleAuto) {
        const pk = qs.get("pick") === "endless" ? "endless" : "campaign";
        battleCfg = { mode: pk, diff: qs.get("diff") === "easy" ? "easy" : "std" };
        if (pk === "campaign") {
          const lv = parseInt(qs.get("level") || "0", 10);
          if (lv >= 1 && lv <= CAMP_LEVELS.length) { battleCfg.campLevel = lv; startBattleRun(); return; }
          renderCampaignMap(battleCfg.diff); return;
        }
        startBattleRun(); return;
      }
      battleSetup();
      return;
    }
    if (!battleS) { startBattleRun(); return; }
    if (battleS.over || battleS.done) return;
    renderBattleLevel();
  }

  function miniStat(v, l) {
    return '<div class="card stat" style="flex-direction:column;gap:2px;text-align:center">'
      + '<div class="s-num num">' + v + '</div><div class="s-label">' + l + "</div></div>";
  }

  // 鼠标在页面内点击（非按钮/字母格）→ 自动聚焦当前输入框，打字随时可用
  document.addEventListener("click", (e) => {
    if (e.target.closest("button, a, .icon-btn, .wf-chip, .rate-btn, .lb")) return;
    const inp = document.querySelector("#spellInput, #bInput, #dInput");
    if (inp && !inp.disabled) inp.focus();
  });
  // 学习焦点态键盘：空格翻面 / 1-4 评分 / L 发音 / Esc 退出确认（输入框内不拦截）
  document.addEventListener("keydown", function (e) {
    if (!document.body.classList.contains("study-focus-page") || mode !== "normal" || !session) return;
    const tag = (e.target && e.target.tagName) || "";
    if (/INPUT|TEXTAREA|SELECT/.test(tag) || (e.target && e.target.isContentEditable)) return;
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    if (document.querySelector(".modal-mask")) return;
    if (e.key === " " || e.code === "Space") {
      if (document.querySelector("#gateBox")) return;
      e.preventDefault(); flip();
    } else if (e.key === "l" || e.key === "L") {
      e.preventDefault(); listen();
    } else if (e.key === "Escape") {
      e.preventDefault(); confirmExitStudy();
    } else if (e.key >= "1" && e.key <= "4") {
      if (!flipped || answering || document.querySelector("#gateBox")) return;
      const btns = document.querySelectorAll("#rateRow .rate-btn");
      const b = btns[parseInt(e.key, 10) - 1];
      if (b) { e.preventDefault(); b.click(); }
    }
  });
  // URL 带 auto=1（首页主任务 CTA 一键直达）→ 自动开始；普通导航仍先进入口页
  if (qs.get("auto") === "1" && (qs.get("deck") || qs.get("mode"))) startSession(mode);
  else renderEntry();
})();

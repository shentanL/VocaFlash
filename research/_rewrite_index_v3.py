# -*- coding: utf-8 -*-
"""首页视觉大洗牌 v3：动态极光背景 / 玻璃拟态主卡 / 发光航道 / 优雅问候。
功能逻辑与 id 全部保留，只增强视觉结构与类名。"""
import io, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

JS = r"""/* 首页 — 深蓝夜空 × 金色航标：视觉大洗牌版
   保留严谨引导（唯一主任务=通关路径当前关卡），全站视觉升级：
   动态极光背景 / 玻璃拟态主卡 / 发光航道 / 逐层浮现。 */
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
  ]).then((rs) => {
    const ov = rs[0], due = rs[1], cd = rs[2], stages = rs[3];
    renderAll(ov, due, cd, stages);
  });

  function deckKey(due) {
    let k = store.get("deck", "zhuanshengben");
    const decks = due ? due.decks.filter((d) => d.key !== "cartoon") : [];
    if (decks.length && !decks.some((d) => d.key === k)) k = decks[0].key;
    return k;
  }

  function renderAll(ov, due, cd, stages) {
    if (!ov) { app.innerHTML = emptyState("alert", "后端未连接", "请先启动 VocaFlash 后端（start.bat）"); return; }
    const dk = due ? deckKey(due) : "zhuanshengben";
    const ddeck = due ? due.decks.find((d) => d.key === dk) : null;
    let chips = "";
    if (due) due.decks.filter((d) => d.key !== "cartoon").forEach((d) => {
      DECK_NAMES[d.key] = d.name;
      chips += '<button class="chip' + (d.key === dk ? " active" : "") + '" data-deck="' + d.key + '">'
        + esc(d.name) + "</button>";
    });

    const dueN = ddeck ? ddeck.due : 0, newN = ddeck ? ddeck.new : 0;
    const pathState = Path.get();
    const diagDone = pathState.diagnostic_done;
    const stagesList = (stages && stages.stages) || [];
    const curStage = diagDone && stagesList.length ? Path.stageById(stagesList, pathState.stage_id) : null;

    const revN = Math.min(dueN, 10), newWordN = Math.min(newN, 5);
    const hasWords = revN > 0 || newWordN > 0;
    const wordMin = Math.max(1, Math.round((revN + newWordN) * 0.35));
    const today = new Date().toLocaleDateString("zh-CN", { month: "long", day: "numeric", weekday: "long" });

    app.innerHTML =
      '<div class="home-stage">'
      + '<div class="aurora a1"></div><div class="aurora a2"></div><div class="aurora a3"></div>'

      + '<header class="home-hero-head">'
      + '<div class="greet-line"><span class="greet-dot"></span><span class="greet-word">' + greet + '</span></div>'
      + '<div class="greet-sub">' + today + ' · 当前词库：' + esc(DECK_NAMES[dk] || "") + '</div>'
      + '</header>'

      + renderCdBanner(cd)

      + (progressLoad("study") ? '<div class="resume-bar card mb14"><span class="q-ic tone-blue">' + icon("rotate", 17) + "</span>"
        + '<span class="grow rb-t">上次背单词学到一半，继续把剩下的啃完？</span>'
        + '<a class="btn btn-blue" href="/study">' + icon("play", 14) + "继续</a></div>" : "")

      + renderMainCard(diagDone, curStage, stagesList, pathState)

      + renderWordCard(hasWords, revN, newWordN, wordMin, dk, chips, diagDone)

      + '</div>';

    // 词库切换
    document.querySelectorAll("#deckChips .chip").forEach((c) => {
      c.onclick = () => {
        document.querySelectorAll("#deckChips .chip").forEach((x) => x.classList.remove("active"));
        c.classList.add("active");
        const k = c.dataset.deck;
        store.set("deck", k);
        const d = due.decks.find((x) => x.key === k);
        const r1 = document.querySelector("#stepRev");
        const r2 = document.querySelector("#stepNew");
        if (r1) r1.textContent = Math.min(d.due, 10);
        if (r2) r2.textContent = Math.min(d.new, 5);
        const cm = $("ctaMicro"); if (cm) cm.href = "/study?deck=" + k + "&mode=micro";
        const ws = $("ctaWords"); if (ws) ws.href = "/study?deck=" + k;
        sfx.play("tap");
      };
    });
    const ws = $("welcomeSkip");
    if (ws) ws.onclick = () => { store.set("coach_intro", "1"); const wc = document.querySelector(".home-welcome"); if (wc) wc.remove(); ws.remove(); sfx.play("tap"); };
    // 逐层浮现：滚动进入视口时加 .in
    requestAnimationFrame(() => {
      document.querySelectorAll(".home-reveal").forEach((el, i) => {
        el.style.animationDelay = (0.06 * i) + "s";
        el.classList.add("in");
      });
    });
  }

  /* ===== 唯一主任务卡 ===== */
  function renderMainCard(diagDone, curStage, stagesList, pathState) {
    if (!diagDone || !curStage) {
      const welcomed = store.get("coach_intro");
      return '<section class="home-panel home-reveal main-panel">'
        + '<div class="panel-glow"></div>'
        + '<div class="panel-inner">'
        + '<div class="kicker"><span class="kicker-line"></span>从 46 分到 146 分<span class="kicker-line"></span></div>'
        + '<h2 class="main-title">你的通关路径</h2>'
        + (welcomed ? "" : '<div class="home-welcome">' + icon("heart", 14) + " 这儿没有老师骂你。8 个阶段，一次只做一件事；错了只进本子不挨骂，错了才长分。</div>")
        + '<p class="main-desc">先花 3 分钟做 10 题起点诊断，我按你的真实水平排好队——诊断完，首页只给你一个任务，照着做就行。</p>'
        + '<div class="path-chain home-path">' + Path.pathHTML(stagesList, pathState) + "</div>"
        + '<button class="btn btn-primary btn-lg btn-block mt14 home-cta" id="diagBtn">' + icon("flag", 16) + "测一下我的起点（10 题 · 约 3 分钟）</button>"
        + (welcomed ? "" : '<button class="btn btn-ghost btn-block mt8" id="welcomeSkip">' + icon("eye", 14) + "先逛逛，不测</button>")
        + '</div></section>';
    }
    const progress = pathState.quests_in_stage;
    const dots = [];
    for (let i = 0; i < Path.QUESTS_PER_STAGE; i++) {
      dots.push('<i class="q-dot' + (i < progress ? " on" : "") + '"></i>');
    }
    return '<section class="home-panel home-reveal main-panel">'
      + '<div class="panel-glow"></div>'
      + '<div class="panel-inner">'
      + '<div class="stage-badge"><span class="sb-num">' + curStage.id + '</span><span class="sb-tag">第 ' + curStage.id + ' 关</span>'
      + '<span class="sb-score">' + curStage.score_from + " → " + curStage.score_to + " 分</span></div>"
      + '<h2 class="main-title">' + esc(curStage.title) + '</h2>'
      + '<div class="why-box">' + icon("bulb", 14) + " 为什么做这个：" + esc(curStage.why) + "</div>"
      + '<div class="quest-box home-quest">'
      + '<div class="q-ic tone-gold">' + icon("target", 18) + "</div>"
      + '<div class="grow"><div class="fs14 quest-label">今日唯一任务</div>'
      + '<div class="dim fs13">' + esc(curStage.quest) + "</div></div>"
      + '<div class="q-dots">' + dots.join("") + "</div></div>"
      + '<div class="quest-actions">'
      + '<a class="btn btn-primary btn-lg home-cta" id="startStage" href="' + esc(curStage.deep_link || curStage.href || "/practice?tab=exam") + '">' + icon("play", 15) + "开始今日任务</a>"
      + '<button class="btn btn-ghost" id="questDone">' + icon("check", 15) + "我完成啦</button>'
      + '</div>'
      + '<div class="meta-line">已打卡 ' + pathState.total_quests + " 次 · 本关进度 " + progress + " / " + Path.QUESTS_PER_STAGE + "</div>"
      + '<div class="path-chain home-path">' + Path.pathHTML(stagesList, pathState) + "</div>"
      + '</div></section>';
  }

  /* ===== 单词补给卡 ===== */
  function renderWordCard(hasWords, revN, newWordN, wordMin, dk, chips, diagDone) {
    const label = diagDone ? "单词补给" : "背单词";
    const note = diagDone
      ? "通关任务优先。单词是每天的稳定补给：先复习到期的，再学新词，保持手感。"
      : "先做上面的起点诊断；想先热热身，也可以顺手背几个词。";
    return '<section class="home-panel home-reveal supply-panel">'
      + '<div class="panel-inner">'
      + '<div class="flex-between flex-wrap" style="gap:8px">'
      + '<div class="supply-title">' + icon("layers", 16) + label
      + (hasWords ? ' <span class="pill blue">本次：复习 ' + revN + " · 新 " + newWordN + "</span>" : ' <span class="pill">今日无待办</span>')
      + "</div>"
      + (chips ? '<div class="chips" id="deckChips">' + chips + "</div>" : "")
      + "</div>"
      + (hasWords
        ? '<div class="flex-between flex-wrap mt12" style="align-items:center;gap:10px">'
          + '<div class="fs13 dim">' + note + "</div>"
          + '<div class="btn-row" style="margin:0">'
          + '<a class="btn btn-blue" id="ctaWords" href="/study?deck=' + dk + '">' + icon("play", 14) + "开始 · 约 " + wordMin + " 分钟</a>"
          + '<a class="fs12" id="ctaMicro" href="/study?deck=' + dk + '&mode=micro" style="color:var(--dim);text-decoration:none;white-space:nowrap">' + icon("zap", 12) + " 2 分钟闪电学</a>"
          + "</div></div>"
        : '<div class="fs12 dim mt10">' + note + "</div>")
      + '</div></section>';
  }

  function quickCard(ic, tone, t, sub, href) {
    return '<a class="card quick-card" href="' + href + '"><span class="q-ic ' + tone + '">' + icon(ic, 19) + "</span>"
      + '<span class="q-t">' + t + '</span><span class="q-s">' + sub + "</span></a>";
  }

  /* 倒计时横幅（终点感） */
  function renderCdBanner(cd) {
    const exams = cd ? cd.exams.filter((e) => !e.passed) : [];
    if (!exams.length) return "";
    const e = exams[0];
    return '<div class="cd-banner home-reveal"><div class="cd-orbit"></div>'
      + '<div class="cd-n num">' + e.days_left + "</div>"
      + '<div class="grow"><div class="cd-t">天后 · " + esc(e.name) + "</div>"
      + '<div class="cd-s">' + e.exam_date + " · 每天一轮，稳步到 146</div></div>"
      + icon("flag", 26) + "</div>";
  }

  // 设置倒计时
  document.addEventListener("click", async (ev) => {
    if (ev.target.closest("#cdAdd")) {
      const name = $("cdName").value.trim(), date = $("cdDate").value;
      if (!name || !date) { toast("请填写考试名称和日期", "err"); return; }
      try {
        await apiPost("/api/exam-countdown", { name, exam_date: date, exam_type: "zhuanshengben" });
        toast("倒计时已设置", "ok"); sfx.play("correct");
        setTimeout(() => location.reload(), 500);
      } catch (e) { toast(e.message, "err"); }
    }
  });

  // 从46到146：诊断 / 打卡
  document.addEventListener("click", async (e) => {
    const diag = e.target.closest("#diagBtn");
    if (diag) { store.set("coach_intro", "1"); Path.runDiagnostic(() => location.reload()); return; }
    const qd = e.target.closest("#questDone");
    if (qd) { const sts = await Path.stages(); Path.completeQuest(sts); location.reload(); return; }
  });
})();
"""

open(r'backend/frontend/assets/index.js', 'w', encoding='utf-8', newline='').write(JS)
print('index.js v3 written, len', len(JS))

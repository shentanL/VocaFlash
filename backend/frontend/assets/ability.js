/* V3 能力图谱：四维训练 / 延迟验证 / 阅读迁移（2026-12-05） */
(function () {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"']/g, (c) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const pct = (x) => (x == null ? "—" : Math.round(x * 100) + "%");
  const DIM_ORDER = ["meaning", "recall", "spelling", "context"];
  const WINDOW_LABEL = { "24": "24 小时", "168": "7 天", "720": "30 天" };
  const READING_CAUSES = ["词汇不认识", "词义混淆", "句法看不懂", "指代不清", "细节定位错",
    "主旨概括错", "推理过度", "干扰项误导", "时间不够"];

  let state = { dim: null, mode: "", items: [], idx: 0, score: 0, answered: 0 };
  const MODES = {
    meaning: [["", "基础释义"], ["polysemy", "一词多义"], ["pos", "词性判断"], ["synonym", "近义辨析"]],
    recall: [["", "中译英"], ["word_form", "词形变化"]],
    spelling: [["", "听音写词"]],
    context: [["", "例句语境"], ["cloze", "真题完形"]],
  };

  let mountId = "app";
  function _root() { return document.getElementById(mountId) || document.getElementById("app"); }

  function shell() {
    _root().innerHTML =
      '<section class="card card-pad mb14 ability-shell">'
      + '<div class="flex-between flex-wrap"><div class="card-title">能力与训练</div>'
      + '<span class="fs12 faint">四维分账 · 延迟验证 · 掌握分层 · 专项训练</span></div>'
      + '<div class="tabs mt12" id="abilTabs">'
      + '<button class="tab-btn active" data-ab="overview">' + icon("sparkles", 14) + '概览</button>'
      + '<button class="tab-btn" data-ab="today">' + icon("target", 14) + '今日任务</button>'
      + '<button class="tab-btn" data-ab="train">' + icon("layers", 14) + '四维训练</button>'
      + '<button class="tab-btn" data-ab="reading">' + icon("book", 14) + '阅读迁移</button>'
      + '</div>'
      + '<div class="abil-pane mt14" data-pane="overview">'
      + '<div class="grid grid-2">'
      + '<div class="card card-pad"><div class="card-title">能力图谱 · 四维分账</div>'
      + '<div class="fs12 dim mt6">识别 ≠ 提取 ≠ 拼写 ≠ 语境，各自计分。</div>'
      + '<div id="dimGrid" class="grid grid-2 mt12"></div></div>'
      + '<div class="card card-pad"><div class="card-title">掌握分层 · 期望 vs 实测</div>'
      + '<div class="fs12 dim mt6">稳固=通过≥21天延迟检验；期望来自 FSRS，实测来自延迟探针。</div>'
      + '<div id="masteryBox" class="mt12 fs13"></div></div>'
      + '</div>'
      + '<div class="card card-pad mt14"><div class="card-title">延迟记忆验证</div>'
      + '<div class="fs12 dim mt6">只统计真正做过的测试；没测过 ≠ 答错。</div>'
      + '<div id="delayedGrid" class="grid grid-3 mt12"></div>'
      + '<div id="delayedList" class="mt12"></div></div>'
      + '</div>'
      + '<div class="abil-pane mt14 hidden" data-pane="today">'
      + '<div class="card card-pad"><div class="card-title">今日任务</div>'
      + '<div class="fs12 dim mt6">只统计真实完成量；必做与可选分开。</div>'
      + '<div id="todayGrid" class="grid grid-3 mt12"></div>'
      + '<div id="todayNote" class="fs12 faint mt10"></div></div>'
      + '</div>'
      + '<div class="abil-pane mt14 hidden" data-pane="train">'
      + '<div class="card card-pad"><div class="card-title">四维训练</div>'
      + '<div class="chips mt10" id="dimBtns"></div>'
      + '<div class="chips mt8" id="modeBtns"></div>'
      + '<div id="trainBox" class="mt14"></div></div>'
      + '</div>'
      + '<div class="abil-pane mt14 hidden" data-pane="reading">'
      + '<div class="card card-pad"><div class="card-title">阅读迁移 · 真题</div>'
      + '<div class="fs12 dim mt6">来自真实浙江省专升本真题；答对/答错都计入语境维度。</div>'
      + '<div id="readingList" class="mt12"></div>'
      + '<div id="readingBox" class="mt14"></div></div>'
      + '</div>'
      + '</section>';
  }

  function bindTabs() {
    const tabs = document.querySelectorAll("#abilTabs .tab-btn");
    const panes = document.querySelectorAll(".abil-pane");
    tabs.forEach((b) => {
      b.onclick = () => {
        const key = b.dataset.ab;
        tabs.forEach((x) => x.classList.toggle("active", x === b));
        panes.forEach((p) => p.classList.toggle("hidden", p.dataset.pane !== key));
      };
    });
    if (window.VocaMoments) VocaMoments.tabs($("abilTabs"));
  }

  async function loadPlan() {
    try {
      const p = await apiGet("/api/today/plan");
      const cell = (title, main, sub, tag) =>
        '<div class="card card-pad"><div class="flex-between"><span class="fs12 dim">' + esc(title)
        + '</span><span class="pill ' + (tag === "必做" ? "gold" : "faint") + ' mini">' + tag + '</span></div>'
        + '<div style="font-size:24px;font-weight:700;margin:8px 0 2px">' + main + '</div>'
        + '<div class="fs12 faint">' + sub + "</div></div>";
      $("todayGrid").innerHTML =
        cell("今日新词", p.new.remaining + " 张", "目标 " + p.new.target + " · 已学 " + p.new.done, "必做")
        + cell("到期复习", p.review.due + " 张", "目标 " + p.review.target + " · 已复习 " + p.review.done, "必做")
        + cell("延迟测试", p.delayed.pending + " 项", "24H/7D/30D 到期未测", "必做")
        + cell("薄弱专项", p.weak.total + " 词", p.weak.dims.map((d) => d.label + " " + d.words).join(" · ") || "暂无薄弱记录", "可选")
        + cell("阅读训练", p.reading.suggest + " 篇", "真题共 " + p.reading.passages + " 篇", "可选")
        + cell("错题重练", p.wrong.unmastered + " 题", "错题本未掌握", "可选");
      $("todayNote").innerHTML = "推荐理由：新词/复习按每日配额与到期日计算；延迟测试只算已到期；"
        + "薄弱专项来自四维能力记录；阅读与错题是可选强化。";
    } catch (e) {
      $("todayGrid").innerHTML = '<div class="fs12 faint">今日任务加载失败，稍后重试。</div>';
    }
  }

  async function loadSummary() {
    const r = await apiGet("/api/ability/summary");
    const ab = r.abilities || {};
    const colors = { meaning: "blue", recall: "gold", spelling: "green", context: "night" };
    $("dimGrid").innerHTML = DIM_ORDER.map((d) => {
      const a = ab[d] || { attempts: 0, correct: 0, accuracy: null, words: 0 };
      return '<div class="card card-pad"><div class="flex-between"><span class="pill ' + colors[d] + '">'
        + esc(r.dims[d]) + '</span><span class="fs12 dim">' + a.words + ' 词</span></div>'
        + '<div style="font-size:26px;font-weight:700;margin:10px 0 4px">' + pct(a.accuracy) + '</div>'
        + '<div class="fs12 faint">' + a.correct + " / " + a.attempts + ' 次正确</div></div>';
    }).join("");
    const dl = r.delayed || {};
    $("delayedGrid").innerHTML = ["24", "168", "720"].map((h) => {
      const x = dl[h] || { tested: 0, correct: 0, rate: null, pending: 0, insufficient: true };
      return '<div class="card card-pad"><div class="fs12 dim">' + WINDOW_LABEL[h] + ' 保持</div>'
        + '<div style="font-size:26px;font-weight:700;margin:8px 0 2px">' + pct(x.rate) + '</div>'
        + '<div class="fs12 faint">已测 ' + x.tested + ' · 待测 ' + x.pending
        + (x.avg_delay_days !== null && x.avg_delay_days !== undefined
            ? ' · 平均延迟 ' + x.avg_delay_days + ' 天' : "")
        + (x.insufficient ? ' · <span class="pill faint mini">样本不足</span>' : "") + "</div></div>";
    }).join("");
    const m = r.mastery || {};
    const t = m.tiers || {};
    $("masteryBox").innerHTML =
      '<div class="chips">'
      + '<span class="pill faint mini">新词 ' + (t.new || 0) + '</span>'
      + '<span class="pill blue mini">学习中 ' + (t.learning || 0) + '</span>'
      + '<span class="pill gold mini">脆弱 ' + (t.fragile || 0) + '</span>'
      + '<span class="pill green mini">稳定 ' + (t.stable || 0) + '</span>'
      + '<span class="pill night mini">稳固 ' + (t.durable || 0) + '</span></div>'
      + '<div class="fs12 faint mt8">已学 ' + (m.learned || 0) + ' 词 · '
      + 'FSRS 期望保持率 <b>' + pct(m.expected_recall) + '</b> · '
      + '探针校准 ' + ((m.probe && m.probe.n)
          ? '（n=' + m.probe.n + '，预测 ' + pct(m.probe.predicted_mean)
            + ' / 实测 ' + pct(m.probe.observed_rate) + '）'
          : '（暂无探针样本）')
      + ' · 待测 ' + (m.delayed_pending || 0) + '</div>';
  }

  async function loadDelayed() {
    const r = await apiGet("/api/ability/delayed?limit=20");
    const list = r.pending || [];
    if (!list.length) {
      $("delayedList").innerHTML = '<div class="fs12 faint">暂无到期的延迟测试。</div>';
      return;
    }
    $("delayedList").innerHTML = '<div class="fs12 dim mb8">到期 ' + list.length + ' 项：</div>'
      + list.map((x) => '<div class="flex-between card card-pad mb8" style="padding:10px 12px">'
        + '<span><b>' + esc(x.word) + '</b> <span class="fs12 faint">/' + esc(x.phonetic || "") + "/ "
        + WINDOW_LABEL[String(x.window_hours)] + '</span></span>'
        + '<span><button class="btn btn-ghost btn-sm delayed-no" data-id="' + x.id + '">忘了</button> '
        + '<button class="btn btn-primary btn-sm delayed-yes" data-id="' + x.id + '">记得</button></span></div>').join("");
    $("delayedList").querySelectorAll(".delayed-yes,.delayed-no").forEach((b) => {
      b.onclick = async () => {
        const ok = b.classList.contains("delayed-yes");
        await apiPost("/api/ability/delayed/answer", { test_id: Number(b.dataset.id), correct: ok, quality: ok ? 5 : 1 });
        toast(ok ? "记录：记得" : "记录：忘了", ok ? "ok" : "");
        loadSummary(); loadDelayed();
      };
    });
  }

  function renderModes(dim) {
    const modes = MODES[dim] || [["", "默认"]];
    state.mode = modes[0][0];
    $("modeBtns").innerHTML = modes.map((m) =>
      '<button class="chip mode-btn' + (m[0] === state.mode ? " on" : "") + '" data-mode="' + m[0] + '">'
      + esc(m[1]) + "</button>").join("");
    $("modeBtns").querySelectorAll(".mode-btn").forEach((b) => {
      b.onclick = () => {
        state.mode = b.dataset.mode;
        $("modeBtns").querySelectorAll(".mode-btn").forEach((x) => x.classList.toggle("on", x === b));
        startTrain(state.dim, state.mode);
      };
    });
  }

  function renderTrain() {
    const box = $("trainBox");
    const it = state.items[state.idx];
    if (!it) {
      box.innerHTML = '<div class="card card-pad"><div class="card-title">本组完成</div>'
        + '<div class="mt8">得分 <b>' + state.score + "</b> / " + state.answered + "</div>"
        + '<button class="btn btn-primary mt12" id="againBtn">再来一组</button></div>';
      $("againBtn").onclick = () => startTrain(state.dim, state.mode);
      return;
    }
    const head = '<div class="fs12 faint mb8">第 ' + (state.idx + 1) + " / " + state.items.length
      + ' · 已对 ' + state.score + "</div>";
    if (it.mode === "choice") {
      box.innerHTML = head + '<div class="card card-pad"><div class="fs12 dim">' + esc(it.sub) + '</div>'
        + '<div style="font-size:20px;font-weight:600;margin:10px 0 14px;line-height:1.6">' + esc(it.prompt) + '</div>'
        + '<div class="grid grid-2" id="opts">' + it.options.map((o) =>
          '<button class="btn btn-ghost opt-btn" data-k="' + o.key + '" style="justify-content:flex-start;text-align:left">'
          + '<b style="margin-right:8px">' + o.key + '</b>' + esc(o.text) + "</button>").join("") + "</div>"
        + '<div id="fb" class="mt12"></div></div>';
      box.querySelectorAll(".opt-btn").forEach((b) => {
        b.onclick = async () => {
          box.querySelectorAll(".opt-btn").forEach((x) => (x.disabled = true));
          const r = await apiPost("/api/ability/answer", {
            dim: state.dim, word_id: it.word_id, response: b.dataset.k, seed: it.seed,
            mode: it.qmode || state.mode, qid: it.qid || "",
          });
          const ok = !!r.correct;
          state.answered++; if (ok) state.score++;
          $("fb").innerHTML = ok ? '<span class="pill green">正确</span>'
            : '<span class="pill red">错了 · 正确项 ' + esc(r.expected) + "（" + esc(r.word) + "）</span>";
          setTimeout(() => { state.idx++; renderTrain(); }, ok ? 500 : 1400);
        };
      });
    } else {
      box.innerHTML = head + '<div class="card card-pad"><div class="fs12 dim">' + esc(it.sub) + '</div>'
        + '<div style="font-size:18px;margin:10px 0 12px">' + esc(it.prompt) + "</div>"
        + (it.phonetic ? '<button class="btn btn-ghost btn-sm mb10" id="playBtn">🔊 听发音</button>' : "")
        + '<input class="input" id="ansInput" placeholder="输入英文单词" autocomplete="off" autocapitalize="off" spellcheck="false">'
        + '<div class="mt12"><button class="btn btn-primary" id="submitBtn">提交</button></div>'
        + '<div id="fb" class="mt12"></div></div>';
      if (it.phonetic && $("playBtn")) {
        $("playBtn").onclick = () => speak(it.word || it.prompt);
      }
      const submit = async () => {
        const v = $("ansInput").value.trim();
        if (!v) return;
        $("submitBtn").disabled = true;
        const r = await apiPost("/api/ability/answer", {
          dim: state.dim, word_id: it.word_id, response: v, seed: it.seed,
          mode: it.qmode || state.mode, qid: it.qid || "",
        });
        const ok = !!r.correct;
        state.answered++; if (ok) state.score++;
        $("fb").innerHTML = ok ? '<span class="pill green">拼对了</span>'
          : '<span class="pill red">正确拼写：' + esc(r.expected) + "</span>";
        setTimeout(() => { state.idx++; renderTrain(); }, ok ? 600 : 1600);
      };
      $("submitBtn").onclick = submit;
      $("ansInput").onkeydown = (e) => { if (e.key === "Enter") submit(); };
      $("ansInput").focus();
    }
  }

  async function startTrain(dim, mode) {
    state.dim = dim;
    state.mode = mode || "";
    const r = await apiPost("/api/ability/train", { dim, limit: 10, mode: state.mode });
    state.items = r.items || []; state.idx = 0; state.score = 0; state.answered = 0;
    if (!state.items.length) {
      $("trainBox").innerHTML = '<div class="fs12 faint">没有可用题目（先学几个词再来）。</div>';
      return;
    }
    renderTrain();
  }

  function speak(text) {
    try {
      const u = new SpeechSynthesisUtterance(text);
      u.lang = "en-US"; u.rate = 0.9;
      speechSynthesis.cancel(); speechSynthesis.speak(u);
    } catch (e) {}
  }

  async function loadReading() {
    const r = await apiGet("/api/reading/passages?limit=10");
    $("readingList").innerHTML = (r.items || []).map((p) =>
      '<div class="flex-between card card-pad mb8" style="padding:10px 12px">'
      + '<span><b>' + esc(p.title) + '</b> <span class="fs12 faint">' + (p.year || "") + " · "
      + p.questions + " 题 · " + p.words + ' 词</span></span>'
      + '<button class="btn btn-ghost btn-sm rd-open" data-id="' + p.id + '">进入</button></div>').join("");
    $("readingList").querySelectorAll(".rd-open").forEach((b) => {
      b.onclick = () => openPassage(Number(b.dataset.id));
    });
  }

  async function openPassage(pid) {
    const p = await apiGet("/api/reading/passage/" + pid);
    $("readingBox").innerHTML = '<div class="card card-pad"><div class="card-title">' + esc(p.title) + "</div>"
      + '<div class="fs12 faint mb10">' + esc(p.source || "") + "</div>"
      + '<div style="white-space:pre-wrap;line-height:1.8">' + esc(p.passage) + "</div></div>"
      + p.questions.map((q) => '<div class="card card-pad mb10" data-q="' + q.no + '"><div style="font-weight:600">'
        + q.no + ". " + esc(q.question) + '</div><div class="grid grid-2 mt10">'
        + Object.entries(q.options).map(([k, v]) =>
          '<button class="btn btn-ghost rd-opt" data-q="' + q.no + '" data-k="' + k + '" style="justify-content:flex-start;text-align:left">'
          + "<b style='margin-right:8px'>" + k + "</b>" + esc(v) + "</button>").join("")
        + "</div><div class='mt8 fs12' id='rfb-" + q.no + "'></div></div>").join("");
    $("readingBox").querySelectorAll(".rd-opt").forEach((b) => {
      b.onclick = async () => {
        const qno = Number(b.dataset.q);
        b.parentNode.querySelectorAll(".rd-opt").forEach((x) => (x.disabled = true));
        const r = await apiPost("/api/reading/answer", { pid, question_no: qno, choice: b.dataset.k });
        const fb = $("rfb-" + qno);
        if (r.correct) {
          fb.innerHTML = '<span class="pill green">正确</span> '
            + '<button class="btn btn-ghost btn-sm" data-explain="' + qno + '">AI 解析</button>'
            + '<div class="mt8" id="rx-' + qno + '"></div>';
        } else {
          fb.innerHTML = '<span class="pill red">错了 · 答案 ' + esc(r.answer) + '</span>'
            + '<div class="fs12 faint mt8">选错因（可多选，帮助定位问题）：</div>'
            + '<div class="chips mt6" id="rc-' + qno + '">'
            + READING_CAUSES.map((c) => '<button class="chip cause-btn" data-c="' + esc(c) + '">' + esc(c) + '</button>').join("")
            + '</div><div class="mt8"><button class="btn btn-ghost btn-sm" data-save="' + qno + '">记录错因</button> '
            + '<button class="btn btn-ghost btn-sm" data-explain="' + qno + '">AI 解析</button></div>'
            + '<div class="mt8" id="rx-' + qno + '"></div>';
          fb.querySelectorAll(".cause-btn").forEach((c) => {
            c.onclick = () => c.classList.toggle("on");
          });
          fb.querySelector("[data-save]").onclick = async () => {
            const causes = [...fb.querySelectorAll(".cause-btn.on")].map((x) => x.dataset.c);
            if (!causes.length) { toast("先选一个错因", ""); return; }
            await apiPost("/api/reading/causes", { pid, question_no: qno, choice: b.dataset.k, causes });
            toast("错因已记录", "ok");
          };
        }
        const exBtn = fb.querySelector("[data-explain]");
        if (exBtn) exBtn.onclick = async () => {
          const box = $("rx-" + qno);
          box.innerHTML = '<span class="fs12 faint">AI 正在生成解析（草稿）…</span>';
          try {
            const x = await apiPost("/api/reading/explain", { pid, question_no: qno });
            const ev = x.evidence ? '<div class="card card-pad mt8" style="padding:10px 12px"><div class="fs12 faint">原文证据</div><div style="line-height:1.7">' + esc(x.evidence) + "</div></div>" : "";
            const wo = x.wrong_options ? '<div class="fs12 faint mt8">干扰项：' + esc(x.wrong_options) + "</div>" : "";
            box.innerHTML = '<div class="mt8"><span class="pill ' + (x.status === "ai_draft" ? "gold" : "red") + '">'
              + (x.status === "ai_draft" ? "AI 草稿 · 证据已核验" : "AI 草稿 · 证据未核验") + '</span>'
              + '<div class="mt8" style="line-height:1.8">' + esc(x.analysis || "") + "</div>" + ev + wo
              + '<div class="fs12 faint mt8">' + esc(x.disclaimer || "") + "</div></div>";
          } catch (e) {
            box.innerHTML = '<div class="fs12" style="color:var(--red,#c0392b)">解析生成失败：'
              + esc((e && e.message) || "请稍后再试") + "</div>";
          }
        };
      };
    });
    $("readingBox").scrollIntoView({ behavior: "smooth", block: "start" });
  }

  async function init() {
    if (!_root()) return;
    shell();
    $("dimBtns").innerHTML = DIM_ORDER.map((d) =>
      '<button class="chip" data-dim="' + d + '">' + esc({ meaning: "词义识别", recall: "主动提取", spelling: "拼写", context: "语境理解" }[d]) + "</button>").join("");
    $("dimBtns").querySelectorAll(".chip").forEach((b) => {
      b.onclick = () => { renderModes(b.dataset.dim); startTrain(b.dataset.dim); };
    });
    bindTabs();
    await Promise.all([loadPlan(), loadSummary(), loadDelayed(), loadReading()]);
  }

  const _mount = document.getElementById("abilityMount");
  if (_mount) { mountId = "abilityMount"; init(); }
  else init();
  window.VocaAbility = { mount: (id) => { mountId = id || "app"; return init(); } };
})();

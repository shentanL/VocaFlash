/* 练习中心 — 语法短题组 + 真题演练（一题一屏 · 即时反馈 · 提示/口诀 · 薄弱考点小结） */
(function () {
  const app = $("app");
  const qs = new URLSearchParams(location.search);
  let tab = qs.get("tab") === "exam" ? "exam" : qs.get("tab") === "custom" ? "custom" : "grammar";
  // 会话状态
  let kind = null, sid = null, questions = [], qMap = {}, qi = 0, answered = 0, total = 0, locked = false;
  let examFmt = "choice", examPassage = "", examOptions = [], prevNos = [];
  let answeredNos = {};  // 超星式答题卡：已答题号记录
  let flaggedNos = {};   // 本组内「标记」的题号（只在本页内存里，不发请求、不影响判题）

  /* ---------- Lamp 小工具 ---------- */
  const wide = () => window.matchMedia("(min-width: 1024px)").matches;
  function say(text) { if (window.VF && VF.live) VF.live.say(text); }
  /* 统一用共享 kit 的对话框：原生 <dialog> 自带焦点圈定 / Esc 关闭 / 焦点归位 */
  function formDialog(title, bodyHtml) {
    const d = VF.dialog.open({ title: title, body: bodyHtml, actions: [] });
    d.classList.add("pr-dialog");
    d.setAttribute("aria-labelledby", "vfDialogTitle");
    const form = d.querySelector("form");
    if (form) form.addEventListener("submit", (e) => e.preventDefault());
    return d;
  }
  /* 加载失败：c-state--error + 重试（重试跑同一个 loader） */
  function loadError(e, retry) {
    const z = $("tabBody");
    if (!z) return;
    z.innerHTML = VF.ui.state("error", {
      title: "加载失败",
      reason: (e && e.message) || "",
      action: '<button type="button" class="btn btn-primary" id="retryBtn">' + icon("refresh", 15) + "重试</button>",
    });
    const b = $("retryBtn");
    if (b) b.onclick = retry;
  }

  /* ================= 入口 ================= */
  function tabBtn(key, ic, label) {
    const on = tab === key;
    return '<button type="button" class="tab' + (on ? " active" : "") + '" role="tab" id="tab-' + key + '" data-t="' + key + '"'
      + ' aria-selected="' + (on ? "true" : "false") + '" aria-controls="tabBody" tabindex="' + (on ? "0" : "-1") + '">'
      + icon(ic, 15) + label + "</button>";
  }
  function bindTabs() {
    const tabsEl = $("tabs");
    if (!tabsEl) return;
    const btns = Array.from(tabsEl.querySelectorAll(".tab"));
    const panel = $("tabBody");
    const select = (btn, focus) => {
      tab = btn.dataset.t;
      btns.forEach((x) => {
        const on = x === btn;
        x.classList.toggle("active", on);
        x.setAttribute("aria-selected", on ? "true" : "false");
        x.tabIndex = on ? 0 : -1;
      });
      if (panel) panel.setAttribute("aria-labelledby", btn.id);
      if (focus) btn.focus();
      sfx.play("tap");
      tab === "grammar" ? renderGrammarHome() : tab === "exam" ? renderExamHome() : renderCustomHome();
    };
    btns.forEach((b) => { b.onclick = () => select(b); });
    tabsEl.addEventListener("keydown", (e) => {
      const i = btns.indexOf(document.activeElement);
      if (i < 0) return;
      let j = -1;
      if (e.key === "ArrowRight") j = (i + 1) % btns.length;
      else if (e.key === "ArrowLeft") j = (i - 1 + btns.length) % btns.length;
      else if (e.key === "Home") j = 0;
      else if (e.key === "End") j = btns.length - 1;
      if (j < 0) return;
      e.preventDefault();
      select(btns[j], true);
    });
  }
  function renderHome() {
    kind = null;
    focusMode(false);
    const saved = progressLoad("practice");
    app.innerHTML = '<header class="page-head c-page__head pr-head"><h1 tabindex="-1">练习</h1>'
      + '<p class="sub">按顺序练：先语法热身 → 再做真题 → 错了进错题本，明天再战</p></header>'
      + (saved ? '<div class="resume-bar card pr-resume"><span class="q-ic tone-blue">' + icon("rotate", 17) + "</span>"
        + '<span class="grow rb-t">上次' + (saved.kind === "exam" ? "真题" : saved.kind === "custom" ? "自建题" : "语法") + "练到第 " + Math.min(saved.idx + 1, saved.total) + " / " + saved.total + " 题 · 已答的已记录</span>"
        + '<button type="button" class="btn btn-blue" id="resumeBtn">' + icon("play", 14) + "继续</button>"
        + '<button type="button" class="icon-btn" id="resumeX" title="放弃上次进度" aria-label="放弃上次进度">' + icon("x", 14) + "</button></div>" : "")
      + '<div class="tabs" id="tabs" role="tablist" aria-label="练习">'
      + tabBtn("grammar", "target", "语法练习")
      + tabBtn("exam", "grad", "真题演练")
      + tabBtn("custom", "camera", "自建题库")
      + '</div><div id="tabBody" class="mt14 pr-tabpanel" role="tabpanel" aria-labelledby="tab-' + tab + '">' + skeletonCards(3, 90) + "</div>";
    bindTabs();
    if (saved) {
      $("resumeBtn").onclick = () => { toast("正在恢复上次进度…", ""); resumePractice(saved); };
      $("resumeX").onclick = () => { progressClear("practice"); renderHome(); };
    }
    tab === "grammar" ? renderGrammarHome() : tab === "exam" ? renderExamHome() : renderCustomHome();
    // URL 直达开练: ?tab=grammar&cat=<考点>&auto=1&mode=micro&count=N (错题本「同考点练3题」跳这里)
    if (tab === "grammar" && qs.get("auto") === "1") {
      const cnt = parseInt(qs.get("count"), 10);
      setTimeout(() => startGrammar(qs.get("mode") === "normal" ? "normal" : "micro",
        isNaN(cnt) ? 0 : cnt), 80);
    }
  }

  /* ---------- 语法入口 ---------- */
  let gCategory = qs.get("cat") || null, gMode = "normal";
  function renderGrammarHome() {
    Promise.all([apiGet("/api/practice/grammar/categories"),
                 apiGet("/api/practice/grammar/status").catch(() => null),
                 apiGet("/api/wrongs/stats").catch(() => null)]).then(([d, st, wst]) => {
      const stMap = {};
      let totalU = null;
      if (st && st.total) {
        totalU = st.total;
        (st.categories || []).forEach((x) => { stMap[x.category] = x; });
      }
      // P1-4 薄弱考点行: 错题集中在哪些语法考点(错得最多 = 补课优先级)
      let weakHtml = "";
      const catSet = new Set(d.categories);
      const weak = ((wst && wst.by_category) || []).filter((x) => catSet.has(x.category) && x.unmastered > 0).slice(0, 4);
      if (weak.length) {
        weakHtml = '<section class="card card-pad mb14 pr-weak">'
          + '<h2 class="card-title">' + icon("alert", 15) + '薄弱考点 · 先练错得多的 <span class="pr-note">（来自你的错题本）</span></h2>'
          + '<div class="chips">'
          + weak.map((x) => '<button type="button" class="chip' + (gCategory === x.category ? " active" : "") + '" data-wk="' + esc(x.category) + '">'
            + esc(x.category) + ' <b class="num pr-chip-n">' + x.unmastered + "</b> 题待清</button>").join("")
          + "</div></section>";
      }
      // 考点 chips：按大类分组（词法/动词/从句/句式/词汇/浙江真题），避免 22 个平铺
      const grpOf = (c) => {
        if (c.indexOf("浙江真题") === 0) return "浙江真题";
        const i = c.indexOf("·");
        return i > 0 ? c.slice(0, i) : "其他";
      };
      const groups = {};
      d.categories.forEach((c) => { (groups[grpOf(c)] = groups[grpOf(c)] || []).push(c); });
      const chipHtml = (c, info) => '<button type="button" class="chip' + (gCategory === c ? " active" : "") + '" data-c="' + esc(c) + '">' + esc(c)
        + (info ? ' <b class="num">' + info.unseen + "</b>" : "") + "</button>";
      let chips = '<button type="button" class="chip chip-all' + (gCategory ? "" : " active") + '" data-c="">全部考点'
        + (totalU ? " <b class=\"num\">" + totalU.unseen + "</b>" : "") + "</button>";
      Object.keys(groups).forEach((g) => {
        chips += '<div class="chip-group"><span class="chip-gt">' + esc(g) + "</span>"
          + groups[g].map((c) => chipHtml(c, stMap[c])).join("") + "</div>";
      });
      const summary = totalU
        ? '<div class="fs12 dim mb10">' + icon("target", 13) + " 题库共 <b>" + totalU.total + "</b> 题 · 未做 <b>" + totalU.unseen
          + "</b> · 待复习 <b>" + totalU.review + "</b> · 已做 <b>" + (totalU.total - totalU.unseen) + "</b></div>"
        : "";
      $("tabBody").innerHTML = summary +
        '<div id="gTip" class="mb14"></div>'
        + weakHtml
        + '<section class="card card-pad"><h2 class="card-title">' + icon("target", 17) + "选择考点</h2>"
        + '<div class="chips" id="catChips">' + chips + "</div></section>"
        + '<div class="grid grid-2 mt14 pr-quick-grid">'
        + '<button type="button" class="quick-card" id="gMicro">'
        + '<span class="q-ic tone-gold">' + icon("zap", 19) + "</span>"
        + '<span class="pr-quick__body"><span class="q-t">闪电 5 题 · 约 2 分钟</span><span class="q-s">卡壳时的最低启动门槛</span></span></button>'
        + '<button type="button" class="quick-card" id="gNormal">'
        + '<span class="q-ic tone-blue">' + icon("layers", 19) + "</span>"
        + '<span class="pr-quick__body"><span class="q-t">标准 10 题 · 约 4 分钟</span><span class="q-s">先易后难，建立信心再上难度</span></span></button>'
        + "</div>";
      document.querySelectorAll("#catChips .chip").forEach((c) => {
        c.onclick = () => {
          gCategory = c.dataset.c || null;
          document.querySelectorAll("#catChips .chip").forEach((x) => x.classList.toggle("active", x === c));
          sfx.play("tap");
        };
      });
      document.querySelectorAll("[data-wk]").forEach((c) => {
        c.onclick = () => {
          gCategory = c.dataset.wk || null;
          document.querySelectorAll("#catChips .chip").forEach((x) => x.classList.toggle("active", x.dataset.c === gCategory));
          document.querySelectorAll("[data-wk]").forEach((x) => x.classList.toggle("active", x === c));
          sfx.play("tap");
        };
      });
      $("gMicro").onclick = () => startGrammar("micro");
      $("gNormal").onclick = () => startGrammar("normal");
      apiGet("/api/grammar/reference/daily").then((dd) => {
        if (dd && dd.item && $("gTip")) {
          const it = dd.item;
          $("gTip").innerHTML = '<div class="card card-pad daily-tip pr-tip">'
            + '<div class="grow"><div class="fs12 mono gold mb4">学一点 · 练一点</div>'
            + '<div class="pr-tip__t">' + esc(it.title) + "</div>"
            + '<div class="fs13 dim mt4 pr-tip__rule">' + esc(it.rule) + "</div>"
            + '<div class="fs12 mt6">' + esc(it.examples[0].en) + " — " + esc(it.examples[0].cn) + "</div></div>"
            + '<a class="btn btn-primary" href="/tutorials?tab=ref">' + icon("search", 15) + "速查</a></div>";
        }
      }).catch(() => {});
    }).catch((e) => { loadError(e, renderGrammarHome); });
  }
  async function startGrammar(mode, count) {
    gMode = mode;
    try {
      const body = { category: gCategory, mode: mode };
      if (count) body.count = count;   // P1-3 错题「同考点加练」: count=3
      const d = await apiPost("/api/practice/grammar/session", body);
      kind = "grammar"; sid = d.session_id; questions = d.questions; total = d.total; qi = 0; answered = 0;
      qMap = {}; questions.forEach((q) => { qMap[q.no] = q; });
      progressSave("practice", { kind: "grammar", cat: gCategory, mode: mode, sid: d.session_id, idx: 0, total: total });
      renderQuestion();
    } catch (e) { toast(e.message, "err"); }
  }

  /* ---------- 真题入口（2026-11-25 改为按题型分，不按试卷分） ---------- */
  var EXAM_TYPE_NAMES = { reading: "阅读理解", cloze: "完形填空",
                          banked: "选词填空（15选10）", seven_five: "七选五（句意还原）",
                          vocabulary: "词汇语法",
                          saq: "篇章问答", translation: "翻译", writing: "写作" };
  var EXAM_TYPE_DESC = { reading: "长篇阅读 Passage",
                         cloze: "四选一完形填空",
                         banked: "15 个词选 10 个填空（Banked Cloze）",
                         seven_five: "7 个句子选 5 个还原到文中",
                         vocabulary: "词汇与结构选择",
                         saq: "短答 / 篇章问答",
                         translation: "汉译英 + 英译汉",
                         writing: "作文" };
  var EXAM_TYPE_ORDER = ["reading", "cloze", "banked", "seven_five", "vocabulary",
                         "saq", "translation", "writing"];

  /* 原始数据里 cloze 混了三种（完形/选词填空/七选五），reading 里也混进了完形填空。
     按小节标题细分，保证每种题型单独成卡（2026-11-25 用户要求）。 */
  function refineExamType(s) {
    const t = s.title || "";
    if (/七选五/.test(t)) return "seven_five";
    if (/选词填空|Banked\s*Cloze/i.test(t)) return "banked";
    if (/完形填空/.test(t)) return "cloze";
    return s.type;
  }

  function renderExamHome() {
    apiGet("/api/practice/exams").then((d) => {
      const exams = (d && d.exams) || [];
      // 跨卷展平成「段落」列表，每段带年份/来源
      const secs = [];
      exams.forEach((e) => (e.sections || []).forEach((s) => {
        secs.push(Object.assign({}, s, {
          source: e.source, year: e.year, province: e.province, examTitle: e.title,
          noAnswer: s.has_answer === false,
        }));
      }));
      const byType = {};
      secs.forEach((s) => {
        s.rtype = refineExamType(s);
        (byType[s.rtype] = byType[s.rtype] || []).push(s);
      });
      const types = EXAM_TYPE_ORDER.filter((t) => byType[t] && byType[t].length)
        .concat(Object.keys(byType).filter((t) => EXAM_TYPE_ORDER.indexOf(t) < 0));
      const totalQ = secs.reduce((a, x) => a + (x.question_count || 0), 0);

      let html = '<div class="fs12 dim mb10">' + icon("check", 13)
        + " 按题型练：同一题型跨年份集中刷，比按整卷做更容易看出规律（共 "
        + secs.length + " 段 · " + totalQ + " 题）</div>"
        + '<div class="grid grid-2" id="typeList">';
      types.forEach((t) => {
        const list = byType[t];
        const qn = list.reduce((a, x) => a + (x.question_count || 0), 0);
        const years = list.map((x) => x.year).filter(Boolean);
        const span = years.length ? (Math.min.apply(null, years) + "–" + Math.max.apply(null, years)) : "";
        html += '<button type="button" class="quick-card pr-type" data-type="' + esc(t) + '">'
          + '<span class="flex pr-type__head"><span class="q-t">' + esc(EXAM_TYPE_NAMES[t] || t) + "</span>"
          + '<span class="pill gold">' + list.length + " 段</span></span>"
          + '<span class="q-s">' + qn + " 题" + (span ? " · " + span : "")
          + " · " + esc(EXAM_TYPE_DESC[t] || "") + "</span></button>";
      });
      $("tabBody").innerHTML = html + '</div><div id="secZone"></div>';
      document.querySelectorAll("#typeList .quick-card").forEach((el) => {
        el.onclick = () => showTypeSections(el.dataset.type, byType[el.dataset.type] || []);
      });
      // URL 直达：?tab=exam&source=<source>&section=<section_id>（首页主任务一键直达）
      const wantSrc = qs.get("source"), wantSec = qs.get("section");
      if (wantSrc && wantSec !== null) {
        let target = exams.find((x) => x.source === wantSrc);
        if (!target) target = exams.find((x) => (x.title || "").includes("完整卷"));
        if (target) {
          const sec = (target.sections || []).find((s) => s.section_id === wantSec)
            || target.sections[parseInt(wantSec, 10)];
          if (sec) startExam(target.source, sec.section_id);
        }
      }
    }).catch((e) => { loadError(e, renderExamHome); });
  }

  /* 某题型下的段落列表（跨年份倒序，可搜索） */
  function showTypeSections(type, list) {
    list = list.slice().sort((a, b) => (b.year || 0) - (a.year || 0));
    let html = '<div class="mt14 pr-secs"><div class="flex-between wrap pr-secs__head">'
      + '<div class="card-title">' + icon("grad", 15) + " " + esc(EXAM_TYPE_NAMES[type] || type)
      + ' <span class="pill gold">' + list.length + " 段</span></div>"
      + '<button type="button" class="btn btn-ghost" id="typeBack">' + icon("chevL", 13) + " 返回题型</button></div>"
      + '<input class="input mt10" id="secSearch" aria-label="搜索" placeholder="搜索：年份 / Part / Passage / Section（共 ' + list.length + ' 段）">'
      + '<div id="secList" class="pr-sec-list">';
    list.forEach((s) => {
      const key = ((s.year || "") + " " + (s.title || "") + " " + (s.province || "")).toLowerCase();
      html += '<button type="button" class="quick-card pr-sec sec-row" data-sid="' + esc(s.section_id)
        + '" data-src="' + esc(s.source) + '" data-k="' + esc(key) + '">'
        + '<span class="flex"><span class="fs13">' + esc(s.year) + " 年 · " + esc(s.title) + "</span>"
        + (s.noAnswer ? '<span class="pill faint">部分无答案</span>' : "") + "</span>"
        + '<span class="q-s">' + (s.question_count || 0) + " 题"
        + (s.province ? " · " + esc(s.province) : "") + "</span></button>";
    });
    $("secZone").innerHTML = html + "</div></div>";
    $("typeBack").onclick = () => renderExamHome();
    const bindRows = () => document.querySelectorAll("#secList .sec-row").forEach((el) => {
      el.onclick = () => startExam(el.dataset.src, el.dataset.sid);
    });
    bindRows();
    const si = $("secSearch");
    if (si) {
      si.addEventListener("input", () => {
        const q = (si.value || "").trim().toLowerCase();
        let shown = 0;
        document.querySelectorAll("#secList .sec-row").forEach((el) => {
          const hit = !q || (el.dataset.k || "").indexOf(q) >= 0;
          el.classList.toggle("pr-hidden", !hit);
          if (hit) shown++;
        });
        si.placeholder = q ? "匹配 " + shown + " 段" : "搜索：年份 / Part / Passage / Section（共 " + list.length + " 段）";
      });
    }
    $("secZone").scrollIntoView({ behavior: "smooth", block: "start" });
  }

  function showSections(exam) {
    let wrongLink = "";
    const wn = exam.wrong && exam.wrong.unmastered;
    if (wn > 0) {
      wrongLink = '<a class="btn btn-ghost mt10" href="/wrongs?src=' + encodeURIComponent(exam.title) + '">'
        + icon("alert", 14) + " 本卷错题 " + wn + " 题待清 → 去重练</a>";
    }
    let html = '<section class="card card-pad mt14"><h2 class="card-title">' + icon("layers", 16)
      + esc(exam.title) + '</h2>' + wrongLink + '<div class="grid grid-2 mt14">';
    exam.sections.forEach((s) => {
      html += '<button type="button" class="quick-card' + (s.has_answer === false ? " disabled-card" : "") + '" data-sid="' + esc(s.section_id) + '"'
        + (s.has_answer === false ? ' aria-disabled="true"' : "") + '>'
        + '<span class="q-t">' + esc(s.title) + (s.has_answer === false ? ' <span class="pill faint">未收录答案</span>' : "") + '</span><span class="q-s">' + s.question_count + " 题 · 约 "
        + Math.max(1, Math.round(s.question_count * 0.6)) + " 分钟</span></button>";
    });
    $("secZone").innerHTML = html + "</div></section>";
    $("secZone").scrollIntoView({ behavior: "smooth", block: "nearest" });
    document.querySelectorAll("#secZone .quick-card").forEach((el) => {
      el.onclick = () => {
        const sid = el.dataset.sid;
        const sec = exam.sections.find((x) => x.section_id === sid);
        if (sec && sec.has_answer === false) { toast("本小节未收录答案, 无法判题, 已跳过。请练官方完整卷对应部分", "err"); return; }
        startExam(exam.source, sid);
      };
    });
  }
  async function startExam(source, sectionId) {
    try {
      const d = await apiPost("/api/practice/exams/session", { source, section_id: sectionId });
      kind = "exam"; sid = d.session_id; questions = d.questions; total = d.total; qi = 0; answered = 0;
      examFmt = d.format || "choice"; examPassage = d.passage || ""; examOptions = d.options || []; prevNos = [];
      qMap = {}; questions.forEach((q) => { qMap[q.no] = q; });
      progressSave("practice", { kind: "exam", src: source, sid: d.session_id, sec: sectionId, idx: 0, total: total });
      renderQuestion(examPassage ? { passage: examPassage, title: d.title } : { title: d.title });
    } catch (e) { toast(e.message, "err"); }
  }

  /* 续学：恢复上次未完成会话，从未答题接着做（不再从头来） */
  async function resumePractice(saved) {
    if (!saved.sid) {
      toast("\u4f1a\u8bdd\u7f3a\u5931\uff08sid=" + saved.sid + "\uff0c\u91cd\u65b0\u5f00\u59cb\uff09", "err");
      if (saved.kind === "exam") startExam(saved.src, saved.sec);
      else if (saved.kind === "custom") startCustom();
      else { gCategory = saved.cat || null; startGrammar(saved.mode || "normal"); }
      return;
    }
    try {
      const r = await apiGet("/api/practice/session/" + saved.sid + "/resume");
      if (r.first_no == null) { progressClear("practice"); renderHome(); toast("\u4e0a\u6b21\u8fd9\u7ec4\u5df2\u7ecf\u505a\u5b8c\u4e86", "gold"); return; }
      kind = r.kind; sid = r.session_id;
      questions = r.questions; total = r.total; answered = r.answered_count;
      qMap = {}; questions.forEach((q) => { qMap[q.no] = q; });
      answeredNos = {};
      (r.answered_nos || []).forEach((n) => { answeredNos[n] = true; });
      examFmt = r.format || "choice"; examPassage = r.passage || ""; examOptions = r.options || []; prevNos = [];
      const fi = questions.findIndex((q) => q.no === r.first_no);
      qi = fi >= 0 ? fi : 0;
      progressSave("practice", { kind, sid, idx: answered, total, src: saved.src });
      renderQuestion(examPassage ? { passage: examPassage, title: r.title } : { title: r.title });
      toast("\u5df2\u6062\u590d\uff0c\u4ece\u7b2c " + (qi + 1) + " \u9898\u63a5\u7740\u505a", "ok", 2400);
    } catch (e) {
      toast("\u6062\u590d\u5931\u8d25\uff1a" + e.message, "err");
      if (saved.kind === "exam") startExam(saved.src, saved.sec);
      else if (saved.kind === "custom") startCustom();
      else { gCategory = saved.cat || null; startGrammar(saved.mode || "normal"); }
    }
  }

  
  /* ---------- 自建题库（拍照识别添加试题后练习） ---------- */
  // 答案导入：上传答案文档，按顺序填入该套题目的正确答案/解析
  async function importAnswers(source, file) {
    if (!source) { toast("请先选择一套（点套卡片上的「答案导入」）", "err"); return; }
    if (!file) {
      // 弹个简易选择：当前默认第一套
      return;
    }
    const fd = new FormData();
    fd.append("file", file);
    fd.append("source", source);
    toast("正在解析答案…", "");
    try {
      const r = await apiUpload("/api/practice/custom/apply-answers", fd);
      if (r.matched > 0) {
        toast("搞定！" + r.matched + " 道题已填入正确答案（答案共 " + r.total_answers + " 条）", "ok", 3200);
        sfx.play("complete");
        renderCustomHome();
      } else {
        toast("没匹配上答案（" + (r.skipped || 0) + " 道跳过），试试对应的答案文档", "err", 3600);
      }
    } catch (e) { toast(e.message, "err"); }
  }


  /* ---------- 超星式：标准题型 + 难度 + 组卷 + 逐题校对 ---------- */
  const QTYPE_LIST = ["单选题", "多选题", "判断题", "填空题", "翻译题", "写作题", "阅读理解", "完形填空", "七选五", "简答题", "其他"];
  function qtypePillCls(t) {
    const map = { "翻译题": "gold", "写作题": "gold", "阅读理解": "green", "完形填空": "green", "七选五": "green", "填空题": "blue", "判断题": "blue", "单选题": "blue", "多选题": "blue", "简答题": "blue" };
    return map[t] || "gray";
  }
  function diffDotsHtml(diff) {
    const n = Math.max(1, Math.min(3, diff || 2));
    let h = '<span class="fs12 dim pr-diff" title="难度 ' + n + "/3" + '">';
    for (let i = 1; i <= 3; i++) h += '<i class="pr-dot' + (i <= n ? " on" : "") + '" aria-hidden="true"></i>';
    return h + "</span>";
  }
  function qtypeOptionsHtml(sel) {
    return QTYPE_LIST.map((t) => '<option value="' + t + '"' + (t === sel ? " selected" : "") + ">" + t + "</option>").join("");
  }

  /* 组卷弹窗：选题型 + 难度 + 数量→ 组新卷并立即开练 */
  function composeCustom() {
    const body = '<p class="fs13 dim pr-dlg__lead">像超星学习通那样：选好题型和难度，系统从自建题库抽题组成一份新卷。</p>'
      + '<fieldset class="pr-fieldset"><legend class="pr-legend">选题型</legend><div class="qtype-grid" id="cpTypes">'
      + QTYPE_LIST.map((t) => "<label class='qt-chip'><input type='checkbox' value='" + t + "' checked> " + t + "</label>").join("")
      + "</div></fieldset>"
      + '<fieldset class="pr-fieldset"><legend class="pr-legend">难度</legend><div class="qtype-grid" id="cpDiff">'
      + ["简单", "中等", "难"].map((t, i) => "<label class='qt-chip'><input type='checkbox' value='" + (i + 1) + "' checked> " + t + "</label>").join("")
      + "</div></fieldset>"
      + '<fieldset class="pr-fieldset"><legend class="pr-legend">题数</legend><div class="btn-row pr-counts" id="cpCount">'
      + [5, 10, 20].map((n, i) => '<button type="button" class="btn ' + (i === 1 ? "btn-blue" : "btn-ghost") + ' cp-cnt" data-n="' + n + '" aria-pressed="' + (i === 1) + '">' + n + " 题</button>").join("")
      + "</div></fieldset>"
      + '<div class="btn-row pr-dlg__foot">'
      + '<button type="button" class="btn btn-ghost" id="cpClose">取消</button>'
      + '<button type="button" class="btn btn-primary" id="cpGo">' + icon("play", 16) + " 组卷并开始练习</button></div>";
    const dlg = formDialog("智能组卷（按题型 + 难度抽题）", body);
    let cnt = 10;
    dlg.querySelectorAll(".cp-cnt").forEach((b) => {
      b.onclick = () => {
        cnt = parseInt(b.dataset.n, 10);
        dlg.querySelectorAll(".cp-cnt").forEach((x) => { x.classList.remove("btn-blue"); x.classList.add("btn-ghost"); x.setAttribute("aria-pressed", "false"); });
        b.classList.remove("btn-ghost"); b.classList.add("btn-blue"); b.setAttribute("aria-pressed", "true");
      };
    });
    dlg.querySelector("#cpClose").onclick = () => dlg.close();
    dlg.querySelector("#cpGo").onclick = async () => {
      const qts = Array.from(dlg.querySelectorAll("#cpTypes input:checked")).map((x) => x.value);
      const diffs = Array.from(dlg.querySelectorAll("#cpDiff input:checked")).map((x) => parseInt(x.value, 10));
      if (!qts.length || !diffs.length) { toast("至少选一个题型和一个难度", "err"); return; }
      const btn = dlg.querySelector("#cpGo");
      btn.disabled = true; btn.innerHTML = icon("rotate", 15) + " 正在组卷…";
      try {
        const d = await apiPost("/api/practice/custom/compose", {
          qtypes: qts,
          difficulty_min: Math.min.apply(null, diffs),
          difficulty_max: Math.max.apply(null, diffs),
          count: cnt,
        });
        dlg.close();
        kind = "custom"; sid = d.session_id; questions = d.questions; total = d.total; qi = 0; answered = 0;
        qMap = {}; questions.forEach((q) => { qMap[q.no] = q; });
        progressSave("practice", { kind: "custom", sid: d.session_id, idx: 0, total: total });
        renderQuestion({ title: "组卷练习·" + qts.join("/") + "·" + cnt + "题" });
      } catch (e) { toast(e.message, "err"); btn.disabled = false; btn.innerHTML = icon("play", 16) + " 组卷并开始练习"; }
    };
    const first = dlg.querySelector("#cpTypes input");
    if (first) first.focus();
  }

  /* 逐题校对：改题型/难度/考点 */
  function editCustomQuestion(it) {
    const body = '<p class="pr-qtext">' + esc(it.question) + "</p>"
      + '<div class="pr-form-grid">'
      + '<label class="f-label">题型<select class="input" id="eqType">' + qtypeOptionsHtml(it.qtype || "") + "</select></label>"
      + '<label class="f-label">难度<select class="input" id="eqDiff">'
      + [1, 2, 3].map((n) => "<option value='" + n + "'" + (n === (it.difficulty || 2) ? " selected" : "") + ">" + (n === 1 ? "简单" : n === 2 ? "中等" : "难") + "</option>").join("")
      + "</select></label>"
      + '<label class="f-label">考点/+类别<input class="input" id="eqCat" value="' + esc(it.category || "") + '"></label>'
      + '<label class="f-label">正确答案<input class="input" id="eqAns" value="' + esc(it.correct_answer || "") + '"></label>'
      + "</div>"
      + '<div class="btn-row pr-dlg__foot">'
      + '<button type="button" class="btn btn-ghost" id="eqClose">取消</button>'
      + '<button type="button" class="btn btn-primary" id="eqSave">' + icon("check", 15) + " 保存校对</button></div>";
    const dlg = formDialog("逐题校对", body);
    dlg.querySelector("#eqClose").onclick = () => dlg.close();
    dlg.querySelector("#eqSave").onclick = async () => {
      const body2 = {
        question: it.question,
        options: it.options || {},
        qtype: dlg.querySelector("#eqType").value,
        difficulty: parseInt(dlg.querySelector("#eqDiff").value, 10),
        category: dlg.querySelector("#eqCat").value.trim(),
        correct_answer: dlg.querySelector("#eqAns").value.trim(),
      };
      try {
        await apiPatch("/api/practice/custom/" + it.id, body2);
        toast("已保存", "ok");
        sfx.play("complete");
        dlg.close();
        renderCustomHome();
      } catch (e) { toast(e.message, "err"); }
    };
    const first = dlg.querySelector("#eqType");
    if (first) first.focus();
  }

  /* 自建题库: 勾选批量删除(事件委托, 渲染后也生效) */
  function cqBulkRefresh() {
    const n = document.querySelectorAll(".bulk-sel:checked").length;
    const c = $("cqBulkCnt"); if (c) c.textContent = n;
    const b = $("cqBulkDel"); if (b) b.classList.toggle("hidden", n === 0);
  }
  document.addEventListener("change", (e) => {
    if (e.target && e.target.classList && e.target.classList.contains("bulk-sel")) cqBulkRefresh();
  });
  document.addEventListener("click", async (e) => {
    const b = e.target && e.target.closest ? e.target.closest("#cqBulkDel") : null;
    if (!b) return;
    const ids = Array.from(document.querySelectorAll(".bulk-sel:checked")).map((x) => Number(x.value));
    if (!ids.length) return;
    if (!confirm("删除选中的 " + ids.length + " 道自建题？删除后不可恢复")) return;
    try {
      await apiPost("/api/practice/custom/batch-delete", { ids });
      toast("已删除 " + ids.length + " 道", "ok");
      renderCustomHome();
    } catch (err) { toast(err.message, "err"); }
  });

  function renderCustomHome() {
    apiGet("/api/practice/custom").then((d) => {
      const items = d.items || [];
      const sets = d.sets || [];
      const empty = !items.length;
      let setsHtml = "";
      if (sets.length) {
        setsHtml = '<section class="card card-pad mb14"><h2 class="card-title">' + icon("layers", 16) + "我的套卷（一个文档 = 一套）</h2>"
          + '<div class="pr-sets">'
          + sets.map((s) => {
            const name = s.source || "随手拍 · 手动";
            // 答案覆盖徽章: no_ans>0 = 有选项但未导入答案的选择题(无法判题)
            let ansBadge = "";
            if (s.no_ans > 0) {
              const full = s.no_ans >= (s.count || 0);
              ansBadge = full
                ? '<span class="pill gold" title="本套选择题均未导入答案,先「答案导入」才能练">答案未导入</span>'
                : '<span class="pill faint" title="有 ' + s.no_ans + ' 道选择题未导入答案,开始练习时会跳过">' + s.no_ans + " 题无答案</span>";
            }
            return '<div class="pr-set">'
              + '<button type="button" class="pr-set__main" data-src="' + esc(s.source || "") + '">'
              + '<span class="flex-between pr-set__top"><span class="q-t">' + esc(name) + '</span><span class="pill blue">' + s.count + " 题</span></span>"
              + (ansBadge ? '<span class="pr-set__badges">' + ansBadge + "</span>" : "")
              + '<span class="q-s">' + (s.source ? "整套练习 · 含阅读材料/完形原文" : "照片/手动录入的散题") + "</span></button>"
              + (s.source ? '<button type="button" class="btn btn-ghost btn-sm pr-set__ans" data-ans="' + esc(s.source) + '" title="上传答案文档，自动填入正确答案/解析">' + icon("check", 13) + "答案导入</button>" : "")
              + "</div>";
          }).join("")
          + "</div></section>";
      }
      let listHtml = "";
      if (empty) {
        listHtml = emptyState("camera", "还没有自建题目", "上传文档（docx/pdf/txt）或拍照，识别后一键加入，就能反复练");
      } else {
        listHtml = '<div class="fs12 dim mb10">' + icon("layers", 13) + " 共 " + d.total + " 道自建题</div>"
          + '<div class="pr-list">' + items.map((it, idx) =>
          '<article class="card card-pad paper-card pr-item">'
          + '<label class="sel-box" title="选择这题"><input type="checkbox" class="bulk-sel" value="' + it.id + '" aria-label="选择这题"></label>'
          + '<div class="wc-head">'
          + '<span class="pill blue">' + esc(it.category || "自建题") + "</span>"
          + '<span class="pill ' + qtypePillCls(it.qtype) + '">' + esc(it.qtype || "未归类") + "</span>"
          + diffDotsHtml(it.difficulty)
          + '<span class="grow"></span>'
          + '<button type="button" class="icon-btn" data-edit="' + it.id + '" title="逐题校对：改题型/难度/考点" aria-label="逐题校对：改题型/难度/考点">' + icon("edit", 14) + "</button>"
          + '<button type="button" class="icon-btn" data-del="' + it.id + '" title="删除" aria-label="删除">' + icon("trash", 15) + "</button>"
          + "</div>"
          + '<div class="exam-paper">'
          // 题号 + 衬线题干
          + '<div class="ep-question">'
          + '<span class="ep-no">' + String(idx + 1).padStart(2, "0") + "</span>"
          + '<span class="ep-stem">' + linkWords(it.question) + "</span></div>"
          // 选项竖排 · 答题卡方框
          + (Object.keys(it.options || {}).length
            ? '<div class="ep-options">' + optKeys(it.options).map((k) => {
                const ok = it.correct_answer && k === it.correct_answer;
                return '<div class="ep-opt' + (ok ? " correct" : " missed") + '">'
                  + '<span class="ep-box"></span>'
                  + '<b class="ep-key">' + k + ".</b>"
                  + '<span class="ep-text">' + linkWords(it.options[k]) + "</span></div>";
              }).join("") + "</div>"
            : "")
          // 批改条
          + '<div class="ep-grade">'
          + (it.correct_answer
            ? '<span class="g-ok">正确答案<b>' + esc(it.correct_answer) + "</b></span>"
            : '<span class="g-no">未导入答案</span>')
        + (it.source ? '<span class="g-right" title="来源">' + esc(it.source) + "</span>" : "")
          + "</div>"
          // 材料折叠
          + (it.context
            ? '<div class="ep-material"><button type="button" class="ctx-toggle ep-mat-toggle" data-ctx="cq' + it.id + '">'
              + icon("book", 13) + " 阅读材料 <span class='ctx-arrow'>▸</span></button>"
              + '<div class="ctx-body ep-mat-body hidden" id="cq' + it.id + '">'
              + esc(it.context).replace(/\n/g, "<br>") + "</div></div>"
            : "")
          + "</div>"
          + "</article>").join("") + "</div>";
      }
      $("tabBody").innerHTML =
        '<section class="card card-pad mb14"><h2 class="card-title">' + icon("camera", 17) + "添加试题（识别后勾选加入）</h2>"
        + '<p class="fs13 dim pr-addhint">上传作业/试卷文档（docx/pdf/txt）或拍照 → 自动拆题（阅读文章自动作为大题干、小题独立）→ 勾选加入。</p>'
        + '<div class="btn-row pr-actions">'
        + '<button type="button" class="btn btn-primary" id="docImportBtn" title="支持 Word/PDF/TXT">' + icon("file", 15) + "文档导入</button>"
        + '<button type="button" class="btn btn-ghost" id="photoAddBtn">' + icon("camera", 15) + "拍照识别</button>"
        + (items.length ? '<button type="button" class="btn btn-blue" id="customAllBtn">' + icon("play", 15) + "全部练习（" + items.length + " 题）</button>" : "")
        + (items.length ? '<button type="button" class="btn btn-ghost" id="composeBtn" title="按题型+难度从自建题库抽题组成新卷">' + icon("layers", 15) + "智能组卷</button>" : "")
        + '<button type="button" class="btn btn-ghost" id="ansImportBtn">' + icon("check", 15) + "答案导入</button>"
        + '<button type="button" class="btn btn-ghost hidden" id="cqBulkDel">' + icon("trash", 15) + ' 删除选中 <span id="cqBulkCnt">0</span></button>'
        + '<input type="file" id="photoInput" accept="image/*" multiple class="hidden">'
        + '<input type="file" id="ansInput" accept=".docx,.pdf,.txt,.md" class="hidden">'
        + '<input type="file" id="docInput" accept=".docx,.pdf,.txt,.md" class="hidden">'
        + "</div></section>"
        + setsHtml
        + listHtml;
      $("docImportBtn").onclick = () => $("docInput").click();
      $("docInput").onchange = () => { const f = $("docInput").files[0]; $("docInput").value = ""; if (f) docImport(f); };
      $("photoAddBtn").onclick = () => $("photoInput").click();
      $("photoInput").onchange = () => { const fs = Array.from($("photoInput").files || []); $("photoInput").value = ""; if (fs.length) practiceOcr(fs); };
      const ab = $("customAllBtn");
      if (ab) ab.onclick = () => startCustom(null);
      const cb = $("composeBtn");
      if (cb) cb.onclick = () => composeCustom();
      document.querySelectorAll("[data-edit]").forEach((b) => {
        b.onclick = (e) => {
          e.stopPropagation();
          const it = (d.items || []).find((x) => String(x.id) === b.dataset.edit);
          if (it) editCustomQuestion(it);
        };
      });
      document.querySelectorAll("[data-src]").forEach((el) => {
        el.onclick = (e) => { if (e.target.closest("[data-ans]")) return; startCustom(el.dataset.src || ""); };
      });
      document.querySelectorAll("[data-ans]").forEach((b) => {
        b.onclick = (e) => { e.stopPropagation(); $("ansInput").dataset.src = b.dataset.ans; $("ansInput").click(); };
      });
      const aib = $("ansImportBtn");
      if (aib) aib.onclick = () => { const sets2 = d.sets || []; const withSrc = sets2.filter((s) => s.source); if (!withSrc.length) { toast("还没有套卷，先导入文档", "err"); return; } $("ansInput").dataset.src = withSrc[0].source; $("ansInput").click(); };
      $("ansInput").onchange = () => { const f = $("ansInput").files[0]; const src = $("ansInput").dataset.src || ""; $("ansInput").value = ""; if (f) importAnswers(src, f); };
      document.querySelectorAll("[data-del]").forEach((b) => {
        b.onclick = async () => {
          try { await apiDel("/api/practice/custom/" + b.dataset.del); toast("已删除", ""); renderCustomHome(); }
          catch (e) { toast(e.message, "err"); }
        };
      });
      document.querySelectorAll(".ctx-toggle").forEach((b) => {
        b.onclick = () => {
          const body = document.getElementById(b.dataset.ctx);
          if (body) {
            body.classList.toggle("hidden");
            b.querySelector(".ctx-arrow").textContent = body.classList.contains("hidden") ? "▸" : "▾";
            sfx.play("tap");
          }
        };
      });
    }).catch((e) => { loadError(e, renderCustomHome); });
  }
  async function startCustom(source) {
    try {
      const d = await apiPost("/api/practice/custom/session", { source: source || undefined });
      kind = "custom"; sid = d.session_id; questions = d.questions; total = d.total; qi = 0; answered = 0;
      qMap = {}; questions.forEach((q) => { qMap[q.no] = q; });
      progressSave("practice", { kind: "custom", sid: d.session_id, idx: 0, total: total });
      renderQuestion({ title: (d.source || "自建题库") });
    } catch (e) { toast(e.message, "err"); }
  }
  // 多图智能拼接：相邻图的文本按归一化内容找重叠，去掉重叠部分，让文章连成完整一篇
  const _normLine = (s) => s.toLowerCase().replace(/[^a-z0-9\u4e00-\u9fff]/g, "");
  function mergeTexts(texts) {
    if (!texts.length) return "";
    let acc = (texts[0] || "").trim();
    for (let i = 1; i < texts.length; i++) {
      const b = (texts[i] || "").trim();
      const al = acc.split("\n").map((s) => s.trim()).filter(Boolean);
      const bl = b.split("\n").map((s) => s.trim()).filter(Boolean);
      const an = al.map(_normLine), bn = bl.map(_normLine);
      let overlap = 0;
      for (let k = Math.min(al.length, bl.length); k >= 1; k--) {
        let ok = true;
        for (let j = 0; j < k; j++) { if (an[al.length - k + j] !== bn[j]) { ok = false; break; } }
        if (ok) { overlap = k; break; }
      }
      acc = al.concat(bl.slice(overlap)).join("\n");
    }
    return acc;
  }
  async function practiceOcr(files) {
    const list = Array.isArray(files) ? files : [files];
    if (!list.length) return;
    const btn = $("photoAddBtn");
    const pages = [], unders = [];
    let imgPath = "", conf = 1;
    try {
      for (let i = 0; i < list.length; i++) {
        if (btn && list.length > 1) btn.innerHTML = icon("scan", 15) + " 识别中 " + (i + 1) + "/" + list.length + "…";
        const fd = new FormData();
        fd.append("file", list[i]);
        const r = await apiUpload("/api/wrongs/ocr", fd);
        const t = ((r.ocr && r.ocr.text) || "").trim();
        const lines = (r.ocr && r.ocr.lines) || [];
        if (t || lines.length) pages.push({ text: t, lines: lines, image_path: r.image_path || "" });
        if (r.underlines && r.underlines.length) unders.push(...r.underlines);
        if (r.image_path) imgPath = r.image_path;
        if (r.ocr && typeof r.ocr.confidence === "number") conf = Math.min(conf, r.ocr.confidence);
      }
      if (!pages.length) { toast("没识别到文字，换张清晰的试试", "err"); return; }
      // 多图：逐图解析后智能合并（视觉模型逐页取文 + 文章拼接 + 题目合并）
      showPracticeOcr({ text: pages[0].text, confidence: conf }, imgPath, unders, pages);
    } catch (e) { toast(e.message, "err"); }
    finally { if (btn && list.length > 1) btn.innerHTML = icon("camera", 15) + " 拍照识别"; }
  }
  function showQuestionPicker(pr, title, subtitle, imagePath, source) {
    const body = (subtitle ? '<p class="fs12 dim mb14">' + esc(subtitle) + "</p>" : "")
      + '<div id="pcRows" class="mt8 pr-pick"></div>'
      + '<div class="btn-row mt16 pr-pick__foot">'
      + '<div class="btn-row pr-pick__tools">'
      + '<button type="button" class="btn btn-ghost" id="pcAll">' + icon("check", 14) + "全选</button>"
      + '<button type="button" class="btn btn-ghost" id="pcNone">' + icon("x", 14) + "全不选</button></div>"
      + '<div class="btn-row pr-pick__actions">'
      + '<button type="button" class="btn btn-ghost" id="pcClose">取消</button>'
      + '<button type="button" class="btn btn-primary" id="pcAdd">' + icon("plus", 15) + "加入练习（0）</button></div>"
      + "</div>";
    const dlg = formDialog(title, body);
    const zone = dlg.querySelector("#pcRows");
    const selSet = new Set();
    const selData = {};
    const renderRows = () => {
      const keys = Object.keys(selData);
      zone.innerHTML = keys.length ? keys.map((k) => {
        const d = selData[k];
        const on = selSet.has(k);
        return '<div class="card card-pad mb8 pr-pick__row' + (on ? " is-on" : "") + '">'
          + '<div class="flex-between"><label class="flex pr-pick__label">'
          + '<input type="checkbox" data-cb="' + k + '" ' + (on ? "checked" : "") + '>'
          + '<span class="fs14 pr-pick__q">' + esc(d.question) + "</span></label></div>"
          + (Object.keys(d.options || {}).length ? '<div class="fs12 dim mt6">' + optKeys(d.options).map((o) => o + ". " + d.options[o]).join("　") + "</div>" : "")
          + '<div class="grid grid-3 mt8 pr-pick__fields">'
          + '<label class="f-label">正确答案<input class="input" id="ca' + k + '" value="' + esc(d.correct_answer || "") + '"></label>'
          + '<label class="f-label">题型<select class="input" id="cq' + k + '">' + qtypeOptionsHtml(d.qtype || "") + "</select></label>"
          + '<label class="f-label">难度<select class="input" id="cd' + k + '">'
          + [1, 2, 3].map((n) => "<option value='" + n + "'" + (n === (d.difficulty || 2) ? " selected" : "") + ">" + (n === 1 ? "简单" : n === 2 ? "中等" : "难") + "</option>").join("")
          + "</select></label>"
          + "</div></div>";
      }).join("") : '<div class="dim tac">没拆出题目，试试更清晰的图片或文档</div>';
      zone.querySelectorAll("[data-cb]").forEach((cb) => {
        cb.onchange = () => { if (cb.checked) selSet.add(cb.dataset.cb); else selSet.delete(cb.dataset.cb); renderRows(); };
      });
      const n = selSet.size;
      const btn = dlg.querySelector("#pcAdd");
      btn.innerHTML = icon("plus", 15) + "加入练习（" + n + "）";
      btn.disabled = n === 0;
    };
    dlg.querySelector("#pcClose").onclick = () => dlg.close();
    dlg.querySelector("#pcAll").onclick = () => { Object.keys(selData).forEach((k) => selSet.add(k)); renderRows(); };
    dlg.querySelector("#pcNone").onclick = () => { selSet.clear(); renderRows(); };
    // 填入题目 + 题库匹配结果
    (pr.questions || []).forEach((q, i) => {
      const k = String(i);
      let ans = (q.match && q.match.answer) || "";
      if (!ans && (q.marked_answers || []).length) ans = q.marked_answers[0];
      selData[k] = { no: q.no, question: q.question, options: q.options || {},
                     correct_answer: ans, category: (q.match && q.match.category) || "",
                     qtype: q.qtype || (q.match && q.match.category) || "", difficulty: q.difficulty || 2,
                     context: q.context || "" };
    });
    renderRows();
    // AI 判定补全题型/答案
    const items = (pr.questions || []).map((q) => ({ no: q.no, question: q.question, options: q.options || {} }));
    if (items.length) {
      apiPost("/api/wrongs/classify", { items }).then((r) => {
        (r.items || []).forEach((x) => {
          const d = Object.values(selData).find((s) => s.no === x.no);
          if (!d) return;
          if (!d.correct_answer && x.answer) d.correct_answer = x.answer;
          if (!d.category && x.category) d.category = x.category;
          if (!d.qtype && x.category) d.qtype = x.category;
        });
        renderRows();
        toast("AI 判定完成：已补题型/答案，可手改", "ok", 2600);
      }).catch(() => {});
    }
    dlg.querySelector("#pcAdd").onclick = async () => {
      const items2 = [];
      Object.keys(selData).forEach((k) => {
        if (!selSet.has(k)) return;
        const d = selData[k];
        const ca = dlg.querySelector("#ca" + k), cq = dlg.querySelector("#cq" + k), cd = dlg.querySelector("#cd" + k);
        if (ca) d.correct_answer = ca.value.trim();
        if (cq) d.qtype = cq.value;
        if (cd) d.difficulty = parseInt(cd.value, 10);
        if (d.question && d.question.trim()) {
          items2.push({ question: d.question, options: d.options, correct_answer: d.correct_answer || "",
                        explanation: "", category: d.category || "", qtype: d.qtype || "",
                        difficulty: d.difficulty || 2, image_path: imagePath || "", source: source || "", context: d.context || "" });
        }
      });
      if (!items2.length) { toast("没有可加入的题目", "err"); return; }
      const btn = dlg.querySelector("#pcAdd");
      btn.disabled = true; btn.innerHTML = icon("rotate", 15) + " 正在加入 " + items2.length + " 道…";
      try {
        const r = await apiPost("/api/practice/custom/items", { items: items2 });
        toast("搞定！" + r.count + " 道题已加入自建题库", "ok", 2600);
        sfx.play("complete");
        dlg.close();
        renderCustomHome();
      } catch (e) { toast(e.message, "err"); btn.disabled = false; btn.innerHTML = icon("plus", 15) + "加入练习"; }
    };
  }

  function showPracticeOcr(ocr, imagePath, underlines, pages) {
    const text = (ocr.text || "").trim();
    const sub = ocr.error ? "没识别到文字（" + (ocr.error || "") + "）"
      : "置信度 " + Math.round((ocr.confidence || 0) * 100) + "% · 自动拆分题干/选项 · 题型与正确答案由题库 + AI 判定，可手改";
    // 多图走 parse-multi（逐图视觉取文 + 文章拼接 + 题目合并）；单图走 parse
    const call = (pages && pages.length > 1)
      ? apiPost("/api/wrongs/parse-multi", { pages: pages })
      : apiPost("/api/wrongs/parse", { text: text, lines: ocr.lines || [], image_path: imagePath || "" });
    call.then((pr) => {
      showQuestionPicker(pr, "拍照识别 · 勾选题目加入练习", sub, imagePath);
    }).catch(() => { toast("识别失败，请重试", "err"); });
  }

  function showDocPicker(pr, sourceName) {
    const n = pr.count || (pr.questions || []).length || 0;
    const sub = "文档 " + sourceName + " · 识别出 " + n + " 道题";
    showQuestionPicker(pr, "文档识别 · 勾选题目加入练习", sub, "", (pr.source || sourceName) || "");
  }

  async function docImport(file) {
    const fd = new FormData();
    fd.append("file", file);
    toast("正在解析文档…", "");
    try {
      const r = await apiUpload("/api/practice/custom/parse-doc", fd);
      if (!r.questions || !r.questions.length) { toast("文档里没识别出题目", "err"); return; }
      showDocPicker(r, r.source || file.name);
    } catch (e) { toast(e.message, "err"); }
  }

/* ================= 作答页（一题一屏 · 完形整篇显示 · 选项池作答） ================= */
  function renderPassageHTML(passage, curNo) {
    if (!passage) return "";
    // 高亮空格：匹配 "21. ______"、" 26 "、" 36 " 等题号占位
    let out = esc(passage);
    out = out.replace(/(\d{1,2})\.\s*_{3,}/g, (m, no) => {
      const n = parseInt(no, 10);
      return '<span class="passage-blank' + (n === curNo ? " cur" : "") + '" data-no="' + n + '">' + no + '.</span>';
    });
    out = out.replace(/([^A-Za-z0-9>]|^)(\d{1,2})(\s*)(?=[,.;:!?)\u201d\u2019\u3002\uff0c\uff1b\uff1a\uff01\uff1f]|\s|$)/g, (m, pre, no, sp) => {
      const n = parseInt(no, 10);
      if (n < 1 || n > 99) return m;
      // 完形/选词填空的空格题号：21-71 区间、前后非字母数字
      if (n >= 21 && n <= 71 && !/[A-Za-z0-9]/.test(pre)) {
        return pre + '<span class="passage-blank' + (n === curNo ? " cur" : "") + '" data-no="' + n + '">' + no + '</span>' + sp;
      }
      return m;
    });
    return linkWords(out, true);
  }
  /* 题号导航的无障碍名字：第 n 题 + 状态（不靠颜色） */
  function navLabel(i, done, cur, flag) {
    return "第 " + (i + 1) + " 题" + (cur ? "，当前题" : "") + (done ? "，已作答" : "，未作答") + (flag ? "，已标记" : "");
  }
  /* 超星式答题卡：题号条，已答变绿可看，未答点号直接跳转 */
  function qNavHtml() {
    if (!questions.length || kind === null) return "";
    let h = '<nav class="q-nav" id="qNav" aria-label="题号导航">';
    questions.forEach((q, i) => {
      const done = !!answeredNos[q.no];
      const cur = i === qi;
      const flag = !!flaggedNos[q.no];
      h += '<button type="button" class="q-nav-dot' + (cur ? ' cur' : '') + (done ? ' done' : '') + (flag ? ' flag' : '') + '" data-qi="' + i + '"'
        + (cur ? ' aria-current="step"' : '')
        + ' aria-label="' + navLabel(i, done, cur, flag) + '"'
        + ' title="' + (done ? '\u5df2\u7b54' : '\u672a\u7b54') + ' \u00b7 \u7b2c ' + (i + 1) + ' \u9898">'
        + '<span class="qn-n">' + (i + 1) + '</span>'
        + '<span class="qn-st" aria-hidden="true">' + icon("check", 10) + '</span>'
        + '<span class="qn-fl" aria-hidden="true">' + icon("flag", 10) + '</span>'
        + '</button>';
    });
    return h + "</nav>";
  }
  function bindQNav() {
    const nav = $("qNav");
    if (!nav) return;
    nav.querySelectorAll(".q-nav-dot").forEach((b) => {
      b.onclick = () => {
        const i = parseInt(b.dataset.qi, 10);
        if (i === qi) return;
        if (answeredNos[questions[i].no]) { toast("这题已答过，不能重答", "gold"); return; }
        qi = i; prevNos = [];
        renderQuestion();
      };
    });
  }
  /* 标记本题：只改本题号条与按钮状态，不发请求、不改判题 */
  function toggleFlag(no) {
    const on = !flaggedNos[no];
    if (on) flaggedNos[no] = true; else delete flaggedNos[no];
    const b = $("flagBtn");
    if (b) {
      b.setAttribute("aria-pressed", on ? "true" : "false");
      b.classList.toggle("is-on", on);
      const t = b.querySelector("span");
      if (t) t.textContent = on ? "已标记" : "标记";
    }
    const dot = document.querySelector('.q-nav-dot[data-qi="' + qi + '"]');
    if (dot) {
      dot.classList.toggle("flag", on);
      dot.setAttribute("aria-label", navLabel(qi, !!answeredNos[questions[qi].no], true, on));
    }
    sfx.play("tap");
    say(on ? "已标记第 " + (qi + 1) + " 题" : "已取消标记第 " + (qi + 1) + " 题");
  }
  /* 快捷键说明（与 onKey 的实际键位一一对应） */
  function keysHtml() {
    return '<details class="pr-keys"><summary>快捷键</summary><dl class="pr-keys__list">'
      + '<div><dt>A / B / C / D</dt><dd>选择对应选项作答</dd></div>'
      + '<div><dt>1 / 2 / 3 / 4</dt><dd>同 A / B / C / D</dd></div>'
      + '<div><dt>Enter</dt><dd>答完后进入下一题</dd></div>'
      + "</dl></details>";
  }
  function renderQuestion(meta) {
    locked = false;
    focusMode(true);
    const q = questions[qi];
    const diff = q.difficulty || 0;
    let dots = "";
    if (kind === "grammar" || kind === "custom") {
      for (let i = 1; i <= 3; i++) dots += '<i class="pr-dot' + (i <= diff ? " on" : "") + '" aria-hidden="true"></i>';
    }
    const isBanked = kind === "exam" && examFmt === "banked";
    // 语法与真题阅读/完形都是四选一；仅真题自评（saq/翻译/写作）没有选项
    const isChoice = !isBanked && q.options && Object.keys(q.options).length > 0;
    // 上一题按钮
    const prevBtn = prevNos.length ? '<button type="button" class="btn btn-ghost" id="prevBtn">' + icon("chevL", 15) + "上一题</button>" : "";
    let stem = q.question || "";
    if (isBanked) stem = "第 " + q.no + " 空";
    // 选项区
    let optsHTML = "";
    if (isBanked) {
      // 选项池（七选五 A-G / 选词填空 A-O）
      const pool = examOptions.length ? examOptions : optKeys(q.options || {}).map((k) => ({ key: k, text: q.options[k] }));
      optsHTML = '<div class="opt-pool mt16" id="optList">'
        + '<div class="fs13 dim mb8">' + icon("layers", 13) + " 选项池（点击字母作答）</div>"
        + '<div class="pool-grid">' + pool.map((o) =>
          '<button type="button" class="pool-opt" data-k="' + esc(o.key) + '"><span class="o-key">' + esc(o.key) + "</span><span>"
          + linkWords(o.text || "") + "</span></button>").join("") + "</div></div>";
    } else if (isChoice) {
      optsHTML = '<div class="opt-list mt16" id="optList">'
        + optKeys(q.options).map((k) =>
          '<button type="button" class="opt" data-k="' + k + '"><span class="o-key">' + k + '</span><span>' + linkWords(q.options[k]) + "</span></button>").join("")
        + "</div>";
    }
    const isSelf = (kind === "exam" || kind === "custom") && !isBanked && !isChoice;
    // 自建题的大题干（阅读/完形原文）单独展示，不和小题混在一起
    let material = "";
    if (kind === "custom" && q.context) {
      material = '<section class="card pr-material"><h2 class="card-title pr-material__t">'
        + icon("book", 15) + "大题干/材料（小题另列）</h2><div class='q-passage'>" + linkWords(q.context) + "</div></section>";
    }
    // 阅读原文：宽屏是常驻侧栏，窄屏收进 <details>
    let asideHtml = "";
    if (examPassage) {
      asideHtml = '<details class="pr-passage card"' + (wide() ? " open" : "") + '>'
        + '<summary class="pr-passage__sum">' + icon("book", 15)
        + (isBanked ? "短文（空格处作答）" : "阅读原文")
        + '<span class="pr-passage__hint">点词即查 · 不认识的顺手收进生词本</span>'
        + '</summary><div class="q-passage pr-passage__body">'
        + renderPassageHTML(examPassage, q.no) + "</div></details>";
    }
    if (material) asideHtml += material;
    const flagOn = !!flaggedNos[q.no];
    const qCard = '<section class="card q-card pr-q">'
      + '<div class="pr-q__head">'
      + '<span class="pill blue">' + esc(kind === "grammar" || kind === "custom" ? (q.category || "自建题") : (meta && meta.title || "真题")) + "</span>"
      + ((kind === "grammar" || kind === "custom") && q.is_new !== undefined ? '<span class="pill ' + (q.is_new ? "green" : "gold") + '">' + (q.is_new ? "新题" : "复习") + "</span>" : "")
      + ((kind === "grammar" || kind === "custom") ? '<span class="fs12 faint pr-diff">难度<span class="pr-dots">' + dots + "</span></span>" : "")
      + '<span class="grow"></span>'
      + '<button type="button" class="btn btn-ghost btn-sm pr-flag" id="flagBtn" aria-pressed="' + (flagOn ? "true" : "false") + '">'
      + icon("flag", 14) + "<span>" + (flagOn ? "已标记" : "标记") + "</span></button>"
      + "</div>"
      + '<div class="q-stem">' + linkWords(stem) + "</div></section>";
    app.innerHTML =
      '<h1 class="sr-only" id="prH1" tabindex="-1">练习</h1>'
      + '<div class="session-bar pr-bar">'
      + '<button type="button" class="btn btn-ghost" id="quitBtn">' + icon("chevL", 15) + "退出</button>"
      + '<div class="pbar grow gold" role="progressbar" aria-valuenow="' + answered + '" aria-valuemin="0" aria-valuemax="' + total + '" aria-label="本节进度">'
      + '<div id="pFill" style="width:' + (answered / total * 100) + '%"></div></div>'
      + '<span class="fs12 dim mono pr-bar__n">' + (answered + 1) + " / " + total + "</span></div>"
      + '<div class="pr-navrow">' + qNavHtml() + keysHtml() + "</div>"
      + '<div class="pr-layout' + (asideHtml ? " pr-layout--aside" : "") + '">'
      + (asideHtml ? '<aside class="pr-aside">' + asideHtml + "</aside>" : "")
      + '<div class="pr-main">'
      + qCard
      + (q.hint ? '<button type="button" class="btn btn-ghost mt14" id="hintBtn">' + icon("bulb", 15) + "卡住了？看提示</button>"
        + '<div class="fb-panel hidden" id="hintPanel">' + icon("bulb", 15) + " " + esc(q.hint) + "</div>" : "")
      + optsHTML
      + (optsHTML ? '<div class="fs12 dim mt8 tac pr-opt-hint">\u70b9\u9009\u9879\u4f5c\u7b54 \u00b7 \u53cc\u51fb\u9009\u9879\u91cc\u7684\u5355\u8bcd\u53ef\u67e5\u8bcd</div>' : "")
      + "</div></div>"
      + (isSelf ? renderSelfCheck(q) : "")
      + '<div id="fbZone"></div>'
      + '<div class="nav-row mt10 pr-foot">' + prevBtn
      + '<button type="button" class="btn btn-ghost" id="quitBtn2">' + icon("x", 15) + "结束本节</button></div>";
    $("quitBtn").onclick = () => { toast("\u8fdb\u5ea6\u5df2\u4fdd\u7559\uff0c\u70b9\u300c\u7ee7\u7eed\u300d\u53ef\u4ece\u4e0a\u6b21\u9898\u63a5\u7740\u505a", "ok"); renderHome(); };
    if ($("quitBtn2")) $("quitBtn2").onclick = () => { toast("\u8fdb\u5ea6\u5df2\u4fdd\u7559\uff0c\u70b9\u300c\u7ee7\u7eed\u300d\u53ef\u63a5\u7740\u505a", "ok"); renderHome(); };
    if ($("prevBtn")) $("prevBtn").onclick = prevQ;
    if ($("hintBtn")) $("hintBtn").onclick = () => { $("hintPanel").classList.remove("hidden"); $("hintBtn").classList.add("hidden"); sfx.play("tap"); };
    if ($("flagBtn")) $("flagBtn").onclick = () => toggleFlag(q.no);
    // 回看已答过的题：只读，禁止重复作答（重复提交会报"已作答"并卡住）
    if (answeredNos[q.no]) {
      document.querySelectorAll("#optList .opt, #optList .pool-opt").forEach((b) => { b.disabled = true; });
      const z = $("fbZone");
      if (z) z.innerHTML = '<div class="fb-panel mt14"><div class="flex pr-fb__t">' + icon("check", 15) + " 这道题你已经答过了</div>"
        + '<div class="btn-row mt14"><button type="button" class="btn btn-primary btn-block" id="nextBtn">下一题 ' + icon("arrowR", 15) + "</button></div></div>";
      const nb = $("nextBtn");
      if (nb) nb.onclick = nextQ;
    }
    document.querySelectorAll("#optList .opt, #optList .pool-opt").forEach((b) => { b.onclick = () => answerQ(b.dataset.k, null); });
    if ($("revealBtn")) $("revealBtn").onclick = () => { $("revealZone").classList.remove("hidden"); $("revealBtn").classList.add("hidden"); sfx.play("tap"); };
    if ($("rateYes")) $("rateYes").onclick = () => { const ta = $("selfInput"); if (ta) q.myAnswer = ta.value.trim(); answerQ(null, 1); };
    if ($("rateNo")) $("rateNo").onclick = () => { const ta = $("selfInput"); if (ta) q.myAnswer = ta.value.trim(); answerQ(null, 0); };
    bindQNav();
    const h1 = $("prH1");
    if (h1) h1.focus();
    window.scrollTo({ top: 0, behavior: "smooth" });
  }
  function prevQ() {
    if (!prevNos.length) return;
    qi = prevNos.pop();
    // 上一题是已答过的题：答对数不减（否则进度条/续学数据会被改错）
    renderQuestion(examPassage ? { passage: examPassage, title: questions[qi] && questions[qi].category || "" } : {});
  }
  function renderSelfCheck(q) {
    let extra = "";
    if (q.type === "c2e" && q.chinese) extra += '<div class="fb-panel mt8 pr-chinese">' + icon("pencil", 14) + " 要翻译的中文：<b>" + esc(q.chinese) + "</b></div>";
    if (q.type === "writing" && q.outline) extra += '<section class="card mt8 pr-outline"><h2 class="card-title pr-outline__t">' + icon("list", 14) + "写作提纲</h2><div class=\"q-passage\">" + esc(q.outline) + "</div></section>";
    // 超星式主观题：翻译/作文/简答先给答题框，先动笔再对照
    const isWrite = q.type === "writing" || q.qtype === "写作题";
    const isTrans = q.type === "c2e" || q.type === "e2c" || q.qtype === "翻译题";
    const needsInput = isWrite || isTrans || q.qtype === "简答题";
    const inputBox = needsInput
      ? '<div class="mt14"><label class="f-label pr-field" for="selfInput">' + icon("pencil", 13) + " 先在框里写下你的" + (isWrite ? "作文" : "译文") + "，写完再对照参考答案</label>"
        + '<textarea class="input" id="selfInput" rows="' + (isWrite ? 8 : 4) + '" placeholder="' + (isWrite ? "在这里写你的作文…" : "在这里写你的译文…") + '">' + esc(q.myAnswer || "") + "</textarea></div>"
      : "";
    return '<div id="selfZone" class="pr-self">'
      + extra
      + inputBox
      + '<button type="button" class="btn btn-blue btn-block mt14" id="revealBtn">' + icon("eye", 15) + "查看参考答案</button>"
      + '<div class="hidden mt14" id="revealZone">'
      + '<div class="fb-panel good"><div class="flex pr-fb__t">' + icon("check", 15) + "参考答案</div>"
      + '<div class="mt8 pr-pre">' + esc(q.answer || "（暂无参考）") + "</div></div>"
      + '<div class="fs13 dim mt12 tac">对照参考译文/范文，给自己一个诚实的评价：</div>'
      + '<div class="btn-row mt10 pr-rates">'
      + '<button type="button" class="btn btn-primary" id="rateYes">' + icon("check", 15) + "记住了 / 译对 / 写得不错</button>"
      + '<button type="button" class="btn btn-danger" id="rateNo">' + icon("x", 15) + "没记住 / 差得远</button>"
      + '</div></div></div>';
  }

  function onKey(e) {
    if (kind === null) return;
    // 正在输入框里打字时不要抢 a/b/c/d/Enter
    const t = e.target;
    if (t && (t.tagName === "INPUT" || t.tagName === "TEXTAREA" || t.isContentEditable)) return;
    const map = { a: "A", b: "B", c: "C", d: "D", "1": "A", "2": "B", "3": "C", "4": "D" };
    const k = map[e.key.toLowerCase()];
    if (k && !locked) {
      const btn = document.querySelector('.opt[data-k="' + k + '"]');
      if (btn) answerQ(k);
    } else if (e.key === "Enter" && locked) {
      const nb = $("nextBtn"); if (nb) nb.click();
    }
  }

  async function answerQ(choice, rating) {
    if (locked) return;
    locked = true;
    const q = questions[qi];
    const url = kind === "grammar" ? "/api/practice/grammar/session/" + sid + "/answer"
      : kind === "custom" ? "/api/practice/custom/session/" + sid + "/answer"
      : "/api/practice/exams/session/" + sid + "/answer";
    try {
      const r = await apiPost(url, { question_no: q.no, choice: choice || undefined, rating: rating == null ? undefined : rating });
      answeredNos[q.no] = true;
      const curDot = document.querySelector(".q-nav-dot.cur");
      if (curDot) {
        curDot.classList.add("done");
        curDot.setAttribute("aria-label", navLabel(qi, true, true, !!flaggedNos[q.no]));
        curDot.title = "已答 · 第 " + (qi + 1) + " 题";
      }
      answered++;
      const pv = progressLoad("practice") || {};
      pv.idx = answered; pv.total = total;
      progressSave("practice", pv);
      // 选项着色
      document.querySelectorAll("#optList .opt, #optList .pool-opt").forEach((b) => {
        b.disabled = true;
        if (b.dataset.k === r.correct_answer) {
          b.classList.add("correct");
          b.insertAdjacentHTML("beforeend", '<span class="pr-opt-mark" aria-hidden="true">' + icon("check", 16) + "</span>");
        } else if (b.dataset.k === choice && !r.correct) {
          b.classList.add("wrong");
          b.insertAdjacentHTML("beforeend", '<span class="pr-opt-mark" aria-hidden="true">' + icon("x", 16) + "</span>");
        }
      });
      $("pFill").style.width = (answered / total * 100) + "%";
      const pbEl = document.querySelector(".pr-bar [role='progressbar']");
      if (pbEl) pbEl.setAttribute("aria-valuenow", answered);
      sfx.play(r.correct ? "correct" : "wrong");
      if (r.correct && r.encouragement) toast(r.encouragement, "gold", 1800);

      // 反馈面板
      const fbTitle = (q.type === "c2e" || q.type === "e2c" || q.type === "writing")
        ? (r.correct ? "自评：记住了 / 译对" : "自评：没记住")
        : (r.correct ? "答对了" : (r.correct_answer ? "正确答案：" + r.correct_answer : "这道题还没录入正确答案，可在自建题库点「答案导入」补上"));
      let fb = '<div class="fb-panel ' + (r.correct ? "good" : "bad") + '">'
        + '<div class="flex pr-fb__t">' + icon(r.correct ? "check" : "x", 16) + fbTitle + "</div>";
      if ((q.type === "c2e" || q.type === "e2c" || q.type === "writing") && r.correct_answer)
        fb += '<div class="fb-row dim">参考：' + linkWords(r.correct_answer) + "</div>";
      if (q.myAnswer) {
        const isWrite = q.type === "writing" || q.qtype === "写作题";
        fb += '<div class="fb-row dim">你的' + (isWrite ? "作文" : "译文") + '：<span class="pr-pre-inline">' + esc(q.myAnswer) + "</span></div>";
      }
      if (r.translation) fb += '<div class="fb-row dim">' + linkWords(r.translation) + "</div>";
      if (r.explanation) fb += '<div class="fb-row">' + linkWords(r.explanation) + "</div>";
      if (r.mnemonic) fb += '<div class="fb-mnemonic">' + icon("bulb", 14) + " " + esc(r.mnemonic) + "</div>";
      if (!r.correct) fb += '<div class="fs12 faint mt8">' + icon("rotate", 13) + " 已自动收入错题本</div>";
      if (!r.correct && r.collected_words > 0) fb += '<div class="fs12 faint mt8">' + icon("book", 13) + " 已自动把本题 " + r.collected_words + " 个生词收入生词本，明天复习</div>";
      if (r.tutorial_id) fb += '<a class="btn btn-ghost mt8" href="/tutorials?open=' + r.tutorial_id + '">' + icon("book", 14) + "看对应教程</a>";
      // 自评题（翻译/写作）：可让 AI 点评一次（2026-11-25）
      const isSelfQ = q.type === "c2e" || q.type === "e2c" || q.type === "writing";
      // 无官方答案的题（自评题 / has_answer=false）→ AI 判分（2026-11-26）
      if (isSelfQ || !r.correct_answer) fb += '<button type="button" class="btn btn-ghost mt8" id="aiJudgeBtn">' + icon("sparkles", 14)
        + ' AI 判分 / 点评</button><div id="aiJudgeRes" class="mt8"></div>';
      fb += "</div>";
      const isLast = answered >= total;
      fb += '<div class="btn-row mt14">' + (r.done
        ? '<button type="button" class="btn btn-primary btn-lg btn-block" id="summaryBtn">' + icon("award", 16) + "查看小结</button>"
        : '<button type="button" class="btn btn-primary btn-block" id="nextBtn">' + (isLast ? "查看小结" : "下一题") + icon("arrowR", 15) + "</button>")
        + "</div>";
      $("fbZone").innerHTML = fb;
      say(fbTitle);
      const ajb = $("aiJudgeBtn");
      if (ajb) {
        ajb.onclick = () => {
          if (ajb.disabled) return;
          const box = $("aiJudgeRes");
          const ans = q.myAnswer || "";
          if (!ans) { box.innerHTML = '<div class="fs12 faint">这题没有记录你的作答内容</div>'; return; }
          ajb.disabled = true;
          box.innerHTML = '<div class="fs12 dim">AI 点评中…</div>';
          const stem = q.question || q.prompt || q.stem || "";
          apiPost("/api/ai/judge", { stem: stem, options: q.options || {}, answer: ans, qtype: q.type || "" })
            .then((res) => {
              const V = { correct: "判定：答对了", partial: "判定：部分正确", wrong: "判定：不对", unknown: "暂无法判定" };
              box.innerHTML = '<div class="fb-row"><b>' + (V[res.verdict] || "") + "</b> " + esc(res.reason || "") + "</div>"
                + (res.suggest ? '<div class="fb-row dim">建议：' + esc(res.suggest) + "</div>" : "")
                + (res.source === "local" ? '<div class="fs12 faint mt4">AI 暂不可用，请对照参考答案自行判断</div>' : "");
              ajb.disabled = false;
            })
            .catch((e) => { box.innerHTML = '<div class="fs12 faint">' + esc(e.message) + "</div>"; ajb.disabled = false; });
        };
      }
      $("fbZone").scrollIntoView({ behavior: "smooth", block: "nearest" });
      if (r.done) {
        $("summaryBtn").onclick = () => showSummary(r.summary);
        $("nextBtn") && ($("nextBtn").onclick = () => showSummary(r.summary));
      } else {
        $("nextBtn").onclick = nextQ;
        // 是否进下一题由你自己决定：看完解析点「下一题」再走
      }
    } catch (e) {
      toast(e.message, "err"); locked = false;
      // 超星式兜底：答题接口出错也保证能继续（跳过这题）
      const z = $("fbZone");
      if (z) z.innerHTML = '<div class="fb-panel bad mt14">' + icon("alert", 15) + " " + esc(e.message)
        + '</div><div class="btn-row mt14"><button type="button" class="btn btn-primary btn-block" id="nextBtn">下一题 ' + icon("arrowR", 15) + "</button></div>";
      const nb = $("nextBtn");
      if (nb) nb.onclick = nextQ;
    }
  }
  function nextQ() { prevNos.push(qi); qi++; renderQuestion(); }

  /* ================= 小结 ================= */
  function showSummary(s) {
    progressClear("practice"); focusMode(false);
    if (!s) { renderHome(); return; }
    // U1 出门练成绩回写: 教程页读这个 key 显示"刚练过"横幅
    if (kind === "grammar" && gCategory) {
      try {
        store.set("tut_prac", JSON.stringify({
          cat: gCategory, correct: s.correct, wrong: s.wrong,
          total: s.correct + s.wrong, accuracy: s.accuracy,
          weak: (s.weak_categories || []).length, ts: Date.now(),
        }));
      } catch (e) {}
    }
    sfx.play("complete");
    let weak = "";
    (s.weak_categories || []).forEach((w) => {
      weak += '<a class="chip" href="/tutorials">' + esc(w.category) + " · 错 " + w.wrong + "</a>";
    });
    app.innerHTML = '<section class="card c-state c-state--complete pr-summary">'
      + '<div class="cel-badge pr-summary__badge" id="celBadge">' + icon("award", 38) + "</div>"
      + '<h1 class="pr-summary__title" tabindex="-1">' + esc(s.message || "本组完成") + "</h1>"
      + '<div class="mt20">' + ringSVG(s.accuracy, 130, "正确率") + "</div>"
      + '<div class="grid grid-3 mt20 pr-stats">'
      + '<div class="card stat pr-stat"><div class="s-num num is-ok">' + s.correct + '</div><div class="s-label">答对</div></div>'
      + '<div class="card stat pr-stat"><div class="s-num num is-danger">' + s.wrong + '</div><div class="s-label">答错</div></div>'
      + '<div class="card stat pr-stat"><div class="s-num num is-accent">' + s.best_streak + '</div><div class="s-label">最佳连胜</div></div>'
      + "</div>"
      + (weak ? '<div class="mt20 pr-weakcats"><div class="fs13 dim mb14">薄弱考点（去教程补一补）</div><div class="chips pr-center">' + weak + "</div></div>" : "")
      + '<div id="unknownZone"></div>'
      + '<div class="btn-row mt26 pr-summary__actions">'
      + '<button type="button" class="btn btn-primary btn-lg" id="againBtn">' + icon("refresh", 16) + "再来一组</button>"
      + '<a class="btn btn-ghost" href="/wrongs">' + icon("rotate", 15) + "看错题本</a>"
      + '<button type="button" class="btn btn-ghost" id="backBtn">返回练习</button>'
      + "</div></section>";
    setTimeout(() => burstOn($("celBadge")), 250);
    $("againBtn").onclick = () => { kind === "grammar" ? startGrammar(gMode) : kind === "custom" ? startCustom() : renderHome(); };
    $("backBtn").onclick = renderHome;
    const h1 = app.querySelector("h1");
    if (h1) h1.focus();
    showUnknownWords();
  }

  /* 本题生词：提取未学词，点词可查，一键全收进复习队列 */
  function collectSessionTexts() {
    const texts = [];
    (questions || []).forEach((q) => {
      if (q.question) texts.push(q.question);
      if (q.context) texts.push(q.context);
      Object.keys(q.options || {}).forEach((k) => { if (q.options[k]) texts.push(q.options[k]); });
    });
    if (examPassage) texts.push(examPassage);
    return texts;
  }
  async function showUnknownWords() {
    const texts = collectSessionTexts();
    if (!texts.length) return;
    const zone = $("unknownZone");
    if (!zone) return;
    let r = null;
    try { r = await apiPost("/api/words/extract", { texts: texts.slice(0, 30) }); } catch (e) { return; }
    const words = (r.words || []).slice(0, 15);
    if (!words.length) return;
    zone.innerHTML = '<section class="card mt20 pr-unknown">'
      + '<div class="flex-between pr-unknown__head"><h2 class="card-title pr-unknown__t">' + icon("book", 15) + " 本题生词（点词即查 · 一键全收）</h2>"
      + '<button type="button" class="btn btn-blue btn-sm" id="collectAllWords">' + icon("plus", 14) + "全部加入生词本</button></div>"
      + '<div class="pr-unknown__body">'
      + words.map((w) => '<span class="wl" data-w="' + esc(w.word) + '">' + esc(w.word)
        + (w.count > 1 ? ' <span class="fs11 faint">×' + w.count + "</span>" : "")
        + (w.in_library ? "" : ' <span class="pill gold mini">超纲</span>')
        + "</span>").join("")
      + "</div></section>";
    const cb = $("collectAllWords");
    if (!cb) return;
    cb.onclick = async () => {
      cb.disabled = true; cb.innerHTML = icon("rotate", 14) + " 加入中…";
      let ok = 0;
      for (const w of words) {
        try { await apiPost("/api/words/collect", { word: w.word, source: "套题生词" }); ok++; } catch (e) {}
      }
      cb.innerHTML = icon("check", 14) + " 已加入 " + ok;
      toast("已把 " + ok + " 个生词加入复习队列", "ok", 3000);
      sfx.play("complete");
      cb.disabled = true;
    };
  }

  document.addEventListener("keydown", onKey);
  renderHome();
})();

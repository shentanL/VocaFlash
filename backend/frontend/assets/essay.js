/* 写作翻译 — 作文模板库 + 翻译技巧课（浙江专升本 Part III 翻译 + Part IV 写作）
   借鉴高分模板/翻译技巧 + ADHD 化：口诀、中英对照框架、套用练习、少量多频 */
(function () {
  const app = $("app");
  const CATS = { "议论文": "tone-gold", "书信": "tone-blue", "通知": "tone-green", "图表": "tone-red", "汉译英": "tone-blue", "英译汉": "tone-red" };
  let tab = "template";
  let ex = null; // 练习会话

  function isDone(kind, id) { return store.get("wt_done_" + kind + "_" + id, "0") === "1"; }

  /* ---------- 目录 ---------- */
  const TABS = [
    { key: "template", label: "作文模板", ic: "pencil" },
    { key: "skill", label: "翻译技巧", ic: "bulb" },
    { key: "upgrade", label: "单词升级", ic: "trending" },
    { key: "sentence", label: "万能句型", ic: "sparkles" },
  ];
  function renderList() {
    app.innerHTML = '<div class="page-head"><h1>写作翻译</h1>'
      + '<div class="sub">翻译 30 分 + 写作 30 分 = 60 分 · 先背模板框架，再学技巧，最后上真题</div></div>'
      + '<div class="tabs wt-tabs" id="wtTabs" role="tablist" aria-label="写作翻译分类">'
      + TABS.map((t) => '<button type="button" class="tab' + (tab === t.key ? " active" : "") + '"'
        + ' id="wtTab-' + t.key + '" role="tab" aria-selected="' + (tab === t.key ? "true" : "false") + '"'
        + ' aria-controls="wtBody" tabindex="' + (tab === t.key ? "0" : "-1") + '" data-t="' + t.key + '">'
        + icon(t.ic, 15) + t.label + "</button>").join("")
      + '</div><div id="wtBody" class="mt14" role="tabpanel" aria-labelledby="wtTab-' + tab + '">' + skeletonCards(3, 90) + "</div>";
    const bar = $("wtTabs");
    bar.querySelectorAll(".tab").forEach((t) => {
      t.onclick = () => { tab = t.dataset.t; sfx.play("tap"); renderList(); };
      t.onkeydown = (e) => {
        const list = Array.prototype.slice.call(bar.querySelectorAll(".tab"));
        const i = list.indexOf(t);
        let n = -1;
        if (e.key === "ArrowRight") n = (i + 1) % list.length;
        else if (e.key === "ArrowLeft") n = (i - 1 + list.length) % list.length;
        else if (e.key === "Home") n = 0;
        else if (e.key === "End") n = list.length - 1;
        if (n < 0) return;
        e.preventDefault();
        tab = list[n].dataset.t;
        sfx.play("tap");
        renderList();
        const again = document.querySelector('#wtTabs .tab[data-t="' + tab + '"]');
        if (again) again.focus();
      };
    });
    if (tab === "template") renderTemplates(); else if (tab === "skill") renderSkills(); else if (tab === "upgrade") renderUpgrades(); else renderSentences();
  }

  function renderUpgrades() {
    apiGet("/api/wt/upgrades").then((d) => {
      let html = '<div class="card card-pad mb14"><div class="wt-intro">刘晓燕式提分第一步：'
        + '把作文里的初中词换成高分词，阅卷老师一眼看出你“有货”。共 ' + d.upgrades.length + ' 组，随用随查。</div></div>'
        + '<div class="chips mb14"><input id="upSearch" class="input wt-search" placeholder="搜单词，如 good"></div>'
        + '<div class="grid stagger wt-upgrades">';
      d.upgrades.forEach((u) => {
        html += '<div class="card card-pad"><div class="flex-between"><span class="up-common">' + esc(u.common) + "</span>"
          + '<span class="pill red">升级</span></div>'
          + '<div class="up-adv">' + esc(u.advanced) + "</div>"
          + '<div class="fs12 dim mt4">' + esc(u.zh) + "</div>"
          + (u.example ? '<div class="up-ex mt8">' + esc(u.example) + "</div>" : "") + "</div>";
      });
      html += "</div>";
      $("wtBody").innerHTML = html;
      const inp = $("upSearch");
      if (inp) inp.addEventListener("input", () => {
        const q = inp.value.trim();
        apiGet("/api/wt/upgrades?q=" + encodeURIComponent(q)).then((dd) => {
          let h = '<div class="grid stagger wt-upgrades">';
          dd.upgrades.forEach((u) => {
            h += '<div class="card card-pad"><div class="flex-between"><span class="up-common">' + esc(u.common) + "</span>"
              + '<span class="pill red">升级</span></div><div class="up-adv">' + esc(u.advanced) + "</div>"
              + '<div class="fs12 dim mt4">' + esc(u.zh) + "</div>"
              + (u.example ? '<div class="up-ex mt8">' + esc(u.example) + "</div>" : "") + "</div>";
          });
          $("wtBody").innerHTML = h;
        }).catch(() => {});
      });
    }).catch((e) => { $("wtBody").innerHTML = emptyState("alert", "加载失败", e.message); });
  }
  function renderSentences() {
    apiGet("/api/wt/sentences").then((d) => {
      const PRIOR = ["开头·引出", "主体·原因", "结尾·总结", "观点·个人", "衔接·通用"];
      const groups = {};
      d.sentences.forEach((s) => { const c = s.cat || "其他"; (groups[c] = groups[c] || []).push(s); });
      const cats = PRIOR.filter((c) => groups[c]).concat(Object.keys(groups).filter((c) => PRIOR.indexOf(c) < 0));
      let html = '<div class="card card-pad mb14"><div class="wt-intro">刘晓燕式作文核心：'
        + '背熟这些万能句，考场上“散装组装”成你自己的高分作文。按位置背：开头→主体→结尾。</div></div>';
      cats.forEach((c) => {
        if (!groups[c]) return;
        html += '<div class="wt-group">' + esc(c) + " · " + groups[c].length + " 句</div>";
        groups[c].forEach((s) => {
          html += '<div class="card card-pad mb10"><div class="flex-between"><b>' + esc(s.name) + "</b>"
            + '<span class="pill green">' + esc(s.score || "") + "</span></div>"
            + '<div class="sen-en mt8">' + esc(s.en) + "</div>"
            + '<div class="fs12 dim mt4">' + esc(s.cn) + "</div>"
            + '<div class="sen-use mt8">' + icon("bulb", 12) + " 用在：" + esc(s.use) + "</div>"
            + "</div>";
        });
      });
      $("wtBody").innerHTML = html;
    }).catch((e) => { $("wtBody").innerHTML = emptyState("alert", "加载失败", e.message); });
  }
  function renderTemplates() {
    apiGet("/api/wt/templates").then((d) => {
      let lead = '<button type="button" class="card card-pad wt-review" id="reviewCard">'
        + '<span class="grow">'
        + '<span class="wt-review__kick">作文批改 · 写完就改</span>'
        + '<span class="wt-review__title">粘贴你的作文，AI 逐条点评（不给分数）</span>'
        + '<span class="wt-review__sub">内容 / 语言 / 结构 / 高级表达 四维逐项指出问题 + 具体改法 + 改写示范（未配 AI 时走本地自查）</span></span>'
        + '<span class="btn btn-primary wt-review__go" id="reviewOpen">' + icon("pencil", 15) + "去批改</span>"
        + "</button>";
      let groups = {};
      d.templates.forEach((t) => { (groups[t.category] = groups[t.category] || []).push(t); });
      let html = "";
      Object.keys(groups).forEach((c) => {
        html += '<div class="wt-group">' + esc(c) + " · " + groups[c].length + " 套</div>"
          + '<div class="grid stagger wt-cards">';
        groups[c].forEach((t) => {
          html += '<button type="button" class="card wt-card" data-id="' + t.id + '">'
            + '<span class="wt-card__top"><span class="q-ic ' + (CATS[c] || "tone-gold") + '">' + icon("pencil", 17) + "</span>"
            + '<span class="grow"><span class="q-t">' + esc(t.name) + "</span>"
            + '<span class="q-s">' + esc(t.scenario) + "</span></span></span>"
            + '<span class="wt-card__meta"><span class="fs12 faint">约 ' + t.est_minutes + " 分钟 · 套用练习 " + t.practice_count + " 题</span>"
            + (isDone("template", t.id) ? '<span class="pill green">已读</span>' : "") + "</span></button>";
        });
        html += "</div>";
      });
      $("wtBody").innerHTML = lead + html;
      const rc = $("reviewCard");
      if (rc) rc.onclick = () => openEssayReview();
      const ro = $("reviewOpen");
      if (ro) ro.onclick = (e) => { e.stopPropagation(); openEssayReview(); };
      document.querySelectorAll("#wtBody .wt-card").forEach((el) => { el.onclick = () => openTemplate(parseInt(el.dataset.id, 10)); });
      const want = new URLSearchParams(location.search).get("open");
      if (want) { const m = want.split(":"); if (m[0] === "t") openTemplate(parseInt(m[1], 10)); else if (m[0] === "s") openSkill(parseInt(m[1], 10)); }
    }).catch((e) => { $("wtBody").innerHTML = emptyState("alert", "加载失败", e.message); });
  }

  function renderSkills() {
    apiGet("/api/wt/skills").then((d) => {
      const groups = {};
      d.skills.forEach((t) => { (groups[t.category] = groups[t.category] || []).push(t); });
      let html = "";
      Object.keys(groups).forEach((c) => {
        html += '<div class="wt-group">' + esc(c) + " · " + groups[c].length + " 课</div>"
          + '<div class="grid stagger wt-cards">';
        groups[c].forEach((t) => {
          html += '<button type="button" class="card wt-card" data-id="' + t.id + '">'
            + '<span class="wt-card__top"><span class="q-ic ' + (CATS[c] || "tone-blue") + '">' + icon("bulb", 16) + "</span>"
            + '<span class="grow"><span class="q-t">' + esc(t.name) + "</span>"
            + '<span class="q-s">' + esc(t.mnemonic) + "</span></span></span>"
            + '<span class="wt-card__meta"><span class="fs12 faint">约 ' + t.est_minutes + " 分钟 · 练习 " + t.practice_count + " 题</span>"
            + (isDone("skill", t.id) ? '<span class="pill green">已读</span>' : "") + "</span></button>";
        });
        html += "</div>";
      });
      $("wtBody").innerHTML = html;
      document.querySelectorAll("#wtBody .wt-card").forEach((el) => { el.onclick = () => openSkill(parseInt(el.dataset.id, 10)); });
    }).catch((e) => { $("wtBody").innerHTML = emptyState("alert", "加载失败", e.message); });
  }

  /* ---------- 作文模板详情 ---------- */
  function openTemplate(id) {
    app.innerHTML = skeletonCards(3, 90);
    apiGet("/api/wt/templates/" + id).then((d) => {
      let body = '<div class="l-reading wt-detail">'
        + '<div class="wt-detail__tools">'
        + '<button class="btn btn-ghost" id="backBtn">' + icon("chevL", 15) + "模板库</button>"
        + '<a class="btn btn-ghost" href="/practice?tab=exam">' + icon("target", 15) + "去练真题</a></div>"
        + '<article class="card card-pad wt-detail__head">'
        + '<div class="mb14"><span class="pill gold">' + esc(d.category) + '</span> <span class="pill">约 ' + d.est_minutes + " 分钟</span></div>"
        + '<h1 class="wt-detail__title">' + esc(d.name) + "</h1>"
        + '<div class="wt-detail__sub">' + esc(d.scenario) + "</div>"
        + '<div class="fb-mnemonic mt14">' + icon("bulb", 14) + " 口诀：" + esc(d.mnemonic) + "</div>"
        + "</article>";
      body += '<div class="card card-pad mt14"><div class="card-title">' + icon("layers", 16) + "结构框架 · 照着填就能写</div>";
      d.structure.forEach((sec) => {
        body += '<h2 class="tut-section-h">' + esc(sec.title) + "</h2>";
        sec.frames.forEach((f) => {
          body += '<div class="wt-frame"><div class="grow"><div class="wf-en">' + esc(f.en) + "</div>"
            + '<div class="wf-cn">' + esc(f.cn) + "</div></div>"
            + "</div>";
        });
      });
      body += "</div>";
      body += '<div class="card card-pad mt14"><div class="card-title">' + icon("zap", 16) + "高分短语 · 背这几个就够</div>";
      d.phrases.forEach((p) => {
        body += '<div class="wt-frame wt-frame--accent"><div class="grow"><div class="wf-en">' + esc(p.en) + "</div>"
          + '<div class="wf-cn">' + esc(p.cn) + "</div></div></div>";
      });
      body += "</div>";
      body += '<div class="card card-pad mt14"><div class="card-title">' + icon("book", 16) + "参考范文</div>"
        + '<div class="fs13 dim mb8">' + esc(d.sample.title) + "</div>"
        + '<div class="wt-sample" id="sampleText">' + esc(d.sample.essay) + "</div>"
        + "</div>";
      body += '<div class="card card-pad mt14"><div class="card-title">' + icon("target", 16) + "套用练习 · " + d.practice.length + " 题</div>"
        + '<div id="exZone"></div></div>'
        + '<div class="wt-finish"><button class="btn btn-primary btn-lg" id="doneBtn">' + icon("check", 17)
        + (isDone("template", d.id) ? "再读一遍，温故知新" : "读完了，打卡") + "</button></div>"
        + "</div>";
      app.innerHTML = body;
      $("backBtn").onclick = renderList;
      $("doneBtn").onclick = () => {
        store.set("wt_done_template_" + d.id, "1"); sfx.play("complete"); burstOn($("doneBtn"));
        toast("已打卡，模板收入囊中", "ok");
        setTimeout(() => { renderList(); }, 800);
      };
      loadEx(d.practice, "套用练习");
    }).catch((e) => { app.innerHTML = emptyState("alert", "加载失败", e.message); });
  }

  /* ---------- 翻译技巧详情 ---------- */
  function openSkill(id) {
    app.innerHTML = skeletonCards(3, 90);
    apiGet("/api/wt/skills/" + id).then((d) => {
      let body = '<div class="l-reading wt-detail">'
        + '<div class="wt-detail__tools">'
        + '<button class="btn btn-ghost" id="backBtn">' + icon("chevL", 15) + "技巧库</button>"
        + '<a class="btn btn-ghost" href="/practice?tab=exam">' + icon("target", 15) + "去练真题</a></div>"
        + '<article class="card card-pad wt-detail__head">'
        + '<div class="mb14"><span class="pill blue">' + esc(d.category) + '</span> <span class="pill">约 ' + d.est_minutes + " 分钟</span></div>"
        + '<h1 class="wt-detail__title">' + esc(d.name) + "</h1>"
        + '<div class="fb-mnemonic mt14">' + icon("bulb", 14) + " 口诀：" + esc(d.mnemonic) + "</div>"
        + "</article>";
      body += '<div class="card card-pad mt14"><div class="card-title">' + icon("bulb", 16) + "技巧要点</div>";
      d.points.forEach((p) => {
        body += '<div class="wt-point"><div class="grow"><div class="wp-t">' + esc(p.title) + "</div>"
          + '<div class="wp-en">' + esc(p.ex_en) + "</div>"
          + '<div class="wp-cn">' + esc(p.ex_cn) + "</div>"
          + '<div class="wp-note">' + esc(p.note) + "</div></div>"
          + "</div>";
      });
      body += "</div>";
      body += '<div class="card card-pad mt14"><div class="card-title">' + icon("alert", 16) + "记住这几点</div>";
      d.tips.forEach((t) => { body += '<div class="wt-tip">' + icon("check", 14) + "<span>" + esc(t) + "</span></div>"; });
      body += "</div>";
      body += '<div class="card card-pad mt14"><div class="card-title">' + icon("target", 16) + "小练习 · " + d.practice.length + " 题</div>"
        + '<div id="exZone"></div></div>'
        + '<div class="wt-finish"><button class="btn btn-primary btn-lg" id="doneBtn">' + icon("check", 17)
        + (isDone("skill", d.id) ? "再读一遍，温故知新" : "读完了，打卡") + "</button></div>"
        + "</div>";
      app.innerHTML = body;
      $("backBtn").onclick = renderList;
      $("doneBtn").onclick = () => {
        store.set("wt_done_skill_" + d.id, "1"); sfx.play("complete"); burstOn($("doneBtn"));
        toast("已打卡，技巧收入囊中", "ok");
        setTimeout(() => { renderList(); }, 800);
      };
      loadEx(d.practice, "小练习");
    }).catch((e) => { app.innerHTML = emptyState("alert", "加载失败", e.message); });
  }

  /* ---------- 套用/小练习（一题一屏 · 即时判对错 · 连胜） ---------- */
  function loadEx(list, label) {
    if (!list || !list.length) { $("exZone").innerHTML = ""; return; }
    ex = { list: list, qi: 0, score: 0, streak: 0, best: 0, answered: 0 };
    renderExIntro(label);
  }
  function renderExIntro(label) {
    $("exZone").innerHTML = '<div class="wt-exintro"><span class="q-ic tone-gold">' + icon("zap", 17) + "</span>"
      + '<span class="grow"><span class="q-t">' + esc(label) + " · 边学边填</span>"
      + '<span class="q-s">' + ex.list.length + " 题 · 填对才算真会</span></span>"
      + '<button class="btn btn-primary" id="exStart">' + icon("play", 15) + "开始</button></div>";
    $("exStart").onclick = () => { sfx.play("tap"); renderExQ(); };
  }
  function renderExQ() {
    const q = ex.list[ex.qi];
    let html = '<div class="flex-between mb10"><span class="pill blue">第 ' + (ex.qi + 1) + " / " + ex.list.length + " 题</span>"
      + '<span class="streak-flame' + (ex.streak > 0 ? " lit" : "") + '">' + icon("flame", 15) + " 连胜 " + ex.streak + "</span></div>"
      + '<div class="wt-exstem">' + esc(q.stem) + "</div>"
      + (q.cn ? '<div class="fs13 dim mb8">' + esc(q.cn) + "</div>" : "")
      + '<div class="wt-exrow">'
      + '<input id="exFill" class="input" placeholder="输入答案" autocomplete="off" spellcheck="false">'
      + '<button class="btn btn-primary" id="exSubmit">' + icon("check", 15) + "提交</button></div>"
      + '<div id="exFb"></div>';
    $("exZone").innerHTML = html;
    $("exSubmit").onclick = () => answerEx(q);
    $("exFill").addEventListener("keydown", (e) => { if (e.key === "Enter") answerEx(q); });
    $("exFill").focus();
  }
  function norm(s) { return String(s || "").trim().toLowerCase().replace(/[.!?。！？\s]+$/, ""); }
  function answerEx(q) {
    const inp = $("exFill");
    const val = norm(inp ? inp.value : "");
    const ok = [q.answer].concat(q.accept || []).map(norm);
    const correct = ok.indexOf(val) >= 0;
    if (inp) inp.disabled = true;
    $("exSubmit").disabled = true;
    ex.answered++; ex.streak = correct ? ex.streak + 1 : 0;
    if (correct) ex.score++; ex.best = Math.max(ex.best, ex.streak);
    sfx.play(correct ? "correct" : "wrong");
    let fb = '<div class="fb-panel ' + (correct ? "good" : "bad") + '">'
      + '<div class="wt-fbhead">' + icon(correct ? "check" : "x", 15)
      + (correct ? "填对了！" : "参考答案：" + esc(q.answer)) + "</div>"
      + (!correct && val ? '<div class="fb-row dim">你填的是：' + esc(val) + "</div>" : "")
      + (q.cn && !correct ? '<div class="fb-row dim">' + esc(q.cn) + "</div>" : "")
      + "</div>"
      + '<div class="btn-row mt12">'
      + (ex.answered >= ex.list.length
        ? '<button class="btn btn-primary btn-block" id="exDone">' + icon("award", 15) + "查看结果</button>"
        : '<button class="btn btn-primary btn-block" id="exNext">下一题 ' + icon("arrowR", 14) + "</button>")
      + "</div>";
    $("exFb").innerHTML = fb;
    $("exFb").scrollIntoView({ behavior: "smooth", block: "nearest" });
    const nb = $("exNext"), db = $("exDone");
    if (nb) nb.onclick = () => { ex.qi++; sfx.play("tap"); renderExQ(); };
    if (db) db.onclick = () => renderExResult();
  }
  function renderExResult() {
    const pct = Math.round(ex.score / ex.list.length * 100);
    const msg = pct === 100 ? "全对！这套模板/技巧拿下了"
      : pct >= 70 ? "不错，错的回看一遍" : "别灰心，回看内容再填一遍";
    $("exZone").innerHTML = '<div class="card celebrate mt8">'
      + '<div class="cel-badge">' + icon("trophy", 36) + "</div>"
      + '<h2 class="wt-result__title">' + esc(msg) + "</h2>"
      + '<div class="fs13 dim mt6">填对 ' + ex.score + " / " + ex.list.length + " 题 · 最高连胜 " + ex.best + "</div>"
      + '<div class="mt16">' + ringSVG(pct, 110, "正确率") + "</div>"
      + '<div class="btn-row mt18 wt-result__actions">'
      + '<button class="btn btn-ghost" id="exRetry">' + icon("refresh", 14) + "再练一遍</button>"
      + '<a class="btn btn-primary" href="/practice?tab=exam">' + icon("target", 15) + "上真题练手</a>"
      + "</div>"
      + '<div class="fb-mnemonic mt14">' + icon("bulb", 14) + ' 少量多频：今天先到这，明天再学一课，效果最好</div>'
      + "</div>";
    sfx.play("complete");
    $("exRetry").onclick = () => {
      ex = { list: ex.list, qi: 0, score: 0, streak: 0, best: 0, answered: 0 };
      renderExQ();
    };
  }


  /* ---------- AI 作文批改（DeepSeek 阅卷 + 本地自查兜底） ---------- */
  function openEssayReview() {
    const mask = document.createElement("div");
    mask.className = "modal-mask";
    mask.setAttribute("role", "dialog");
    mask.setAttribute("aria-modal", "true");
    mask.setAttribute("aria-labelledby", "wtReviewTitle");
    mask.innerHTML = '<div class="modal wt-modal"><div class="wt-modal__head"><b class="wt-modal__title" id="wtReviewTitle">' + icon("sparkles", 16) + " AI 作文批改 · 浙江专升本</b>"
      + '<button type="button" class="icon-btn" id="mClose" aria-label="关闭">' + icon("x", 16) + "</button></div>"
      + '<label class="wt-label" for="mPrompt">题目/提纲（可选）</label><input class="input" id="mPrompt" placeholder="如：Why Is Online Shopping So Popular?">'
      + '<label class="wt-label" for="mEssay">你的作文 *</label><textarea class="input" id="mEssay" rows="10" placeholder="把作文粘贴进来…"></textarea>'
      + '<div class="fs12 faint mt4" id="mCount">0 字 · 上限 1500 字（超出部分不参与批改）</div>'
      + '<button class="btn btn-primary btn-block mt14" id="mGo">' + icon("sparkles", 15) + "开始批改</button>"
      + '<button class="btn btn-ghost btn-block mt8" id="mHist">' + icon("clipboard", 14) + " 批改历史</button>"
      + '<div id="mRes" class="mt14"></div>'
      + '<div class="fs12 faint mt10">' + icon("alert", 12) + " 批改结果自动存入「批改历史」（最近 20 条），可随时回看</div></div>";
    document.body.appendChild(mask);
    const closeReview = () => {
      document.removeEventListener("keydown", onReviewKey);
      const opener = $("reviewOpen") || $("reviewCard");
      mask.remove();
      if (opener) opener.focus();
    };
    const onReviewKey = (e) => { if (e.key === "Escape") closeReview(); };
    document.addEventListener("keydown", onReviewKey);
    mask.onclick = (e) => { if (e.target === mask) closeReview(); };
    mask.querySelector("#mClose").onclick = () => closeReview();
    const firstField = mask.querySelector("#mEssay");
    if (firstField) setTimeout(() => firstField.focus(), 40);
    // 字数状态：实时显示，超过 1500 字变红并说明截断
    const taEl = mask.querySelector("#mEssay"), cntEl = mask.querySelector("#mCount");
    const updCount = () => {
      const n = (taEl.value || "").length;
      cntEl.textContent = n > 1500
        ? n + " 字 · 已超出 1500，只批改前 1500 字"
        : n + " 字 · 上限 1500 字";
      cntEl.classList.toggle("is-over", n > 1500);
    };
    taEl.addEventListener("input", updCount);
    // 批改历史（2026-11-25：后端落库后回看）
    mask.querySelector("#mHist").onclick = async () => {
      const z = mask.querySelector("#mRes");
      z.innerHTML = '<div class="fb-panel dim">读取中…</div>';
      try {
        const h = await apiGet("/api/wt/essay-reviews?limit=20");
        const items = (h && h.items) || [];
        if (!items.length) { z.innerHTML = '<div class="fb-panel dim">还没有批改记录，先写一篇试试</div>'; return; }
        z.innerHTML = items.map((it) => '<div class="card card-pad mt8">'
          + '<div class="flex-between"><b class="fs13">' + esc(it.prompt || "（未填题目）") + "</b>"
          + '<span class="fs12 faint">' + esc(String(it.created_at || "").replace("T", " ").slice(0, 16)) + "</span></div>"
          + (it.source === "local" ? '<span class="pill gold">本地自查</span>' : '<span class="pill blue">AI 阅卷</span>')
          + '<div class="wt-hist__body">'
          + esc((it.review || "").slice(0, 500)) + "</div></div>").join("");
      } catch (e) {
        z.innerHTML = '<div class="fb-panel bad">' + esc(e.message) + "</div>";
      }
    };
    mask.querySelector("#mGo").onclick = async () => {
      const essay = mask.querySelector("#mEssay").value.trim();
      const prompt = mask.querySelector("#mPrompt").value.trim();
      if (!essay) { toast("作文不能为空", "err"); return; }
      const z = mask.querySelector("#mRes");
      z.innerHTML = '<div class="fb-panel">' + icon("sparkles", 14) + " AI 正在批改…</div>";
      try {
        const r = await apiPost("/api/ai/essay/review", { essay: essay, prompt: prompt });
        const text = r.review || r.explain || r.text || "";
        z.innerHTML = '<div class="fb-panel ai-panel"><div class="ai-panel__head">'
          + icon("sparkles", 15) + " 批改结果" + (r.source === "local" ? ' <span class="pill gold">本地自查</span>' : ' <span class="pill blue">AI 阅卷</span>') + "</div>"
          + '<div class="ai-panel__body">' + esc(text) + "</div></div>";
        // 2026-11-25：结果落库，可在「批改历史」回看
        if (text) {
          apiPost("/api/wt/essay-reviews",
            { prompt: prompt, essay: essay, review: text, source: r.source || "" }).catch(() => {});
        }
        z.scrollIntoView({ behavior: "smooth", block: "nearest" });
      } catch (e) { z.innerHTML = '<div class="fb-panel bad">' + esc(e.message) + "</div>"; }
    };
  }

  renderList();
})();

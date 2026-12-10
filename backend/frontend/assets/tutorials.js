/* 2026-09 兜底: 旧版 app.js 无 coloredWords(缓存)时回退纯文本, 防例句/文章渲染崩 */
if (typeof window.coloredWords !== "function") { window.coloredWords = function (en) { try { return esc(en); } catch (e) { return String(en == null ? "" : en); } }; }
﻿/* 语法教程 — 20 篇卡片流（CEFR 分级目录 / 阅读进度条 / 例句点听 / 速览模式 / 随堂练习）
   借鉴 British Council：分级目录 · 先读后练 · 少量多频 · 即时反馈；
   借鉴 LetMeEnglish：随堂填空练习 + 一题一屏 + 解析与口诀。 */
(function () {
  const app = $("app");
  const CAT_ORDER = ["词法", "动词", "从句", "特殊句式"];
  const CEFR_BANDS = [
    { key: "", label: "全部" },
    { key: "A1-A2", label: "A1-A2 打基础" },
    { key: "B1", label: "B1 提分" },
    { key: "B2", label: "B2 冲高分" },
  ];
  let speedMode = store.get("tutSpeed", "0") === "1";
  /* 教程进度上云（2026-11-25）：云端为准，本地 localStorage 保留为离线兜底 */
  let cloudProg = {};
  function loadCloudProgress() {
    return apiGet("/api/grammar/tutorials/progress/all").then((d) => {
      cloudProg = (d && d.items) || {};
      Object.keys(cloudProg).forEach((id) => {
        if (cloudProg[id] && cloudProg[id].done) store.set("tut_done_" + id, "1");
      });
    }).catch(() => { /* 离线：继续用本地 */ });
  }
  function saveProgress(tid, patch) {
    cloudProg[tid] = Object.assign({}, cloudProg[tid] || {}, patch);
    return apiPost("/api/grammar/tutorials/progress/set",
      Object.assign({ tutorial_id: tid }, patch)).catch(() => {});
  }
  // 启动时拉一次云端进度，回来后重渲染一次目录（本地已有则不被覆盖）
  loadCloudProgress().then(() => { try { renderList(); } catch (e) {} });
  let lsMode = false;   // false=语法教程, true=长难句
  let refMode = false;  // true=语法速查（Grammar Reference）
  if (new URLSearchParams(location.search).get("tab") === "ref") refMode = true;
  let band = "";                 // 目录筛选档位
  let catFilter = "";            // 考点大类筛选（纯前端过滤，请求不变）
  let currentTutId = 0;
  let ex = null;                 // 随堂练习会话
  /* V1 考点身份: 26 考点 → [icon, 色族]。色族按大类(词法蓝/动词金/从句粉/句式夜), 图标区分细类 */
  const CAT_META = {
    "词法入门": ["grid", "blue"], "词法·名词": ["layers", "blue"], "词法·代词": ["type", "blue"],
    "词法·形副": ["sun", "blue"], "词法·冠数": ["star", "blue"], "词法·介连": ["map", "blue"],
    "词法·语序": ["repeat", "blue"], "词法·限定词": ["eye", "blue"],
    "动词·分类": ["heart", "gold"], "动词·时态": ["clock", "gold"], "动词·语态": ["rotate", "gold"],
    "动词·情态": ["zap", "gold"], "动词·非谓语": ["edit", "gold"], "动词·主谓一致": ["check", "gold"],
    "从句·定语": ["book", "pink"], "从句·名词性": ["target", "pink"], "从句·状语": ["compass", "pink"],
    "句式·虚拟": ["moon", "night"], "句式·倒装": ["repeat", "night"], "句式·强调": ["flag", "night"],
    "句式·反意": ["rotate", "night"], "句式·条件": ["compass", "night"], "句式·引语": ["headphones", "night"],
    "句式·疑问": ["type", "night"], "句式·句型": ["layers", "night"], "句式·特殊": ["zap", "night"],
  };
  function catMeta(cat) { return CAT_META[cat] || ["book", "blue"]; }
  function catBadge(cat, done) {
    const m = catMeta(cat);
    if (done) return '<span class="t-badge tb-done" title="已读完">' + icon("check", 15) + "</span>";
    return '<span class="t-badge tone-' + m[1] + '" title="' + esc(cat) + '">' + icon(m[0], 16) + "</span>";
  }

  function isDone(id) {
    return (cloudProg[id] && cloudProg[id].done) || store.get("tut_done_" + id, "0") === "1";
  }
  function bandOf(c) { return (c === "A1" || c === "A2") ? "A1-A2" : c; }
  function exBest(id) {
    try { const v = JSON.parse(store.get("tut_ex_" + id, "null")); return v && v.best != null ? v : null; } catch (e) { return null; }
  }
  function saveExBest(id, best, total) {
    const prev = exBest(id);
    if (!prev || best > prev.best) store.set("tut_ex_" + id, JSON.stringify({ best: best, total: total, ts: Date.now() }));
  }
  function cefrPill(c) {
    const b = bandOf(c);
    const cls = b === "A1-A2" ? "green" : b === "B1" ? "blue" : "gold";
    return '<span class="pill ' + cls + ' tut-pill">' + esc(b) + "</span>";
  }

  /* ---------- 分段控件（role=radiogroup + 方向键 roving tabindex） ---------- */
  function segOpt(on, attr, value, label, count) {
    return '<button type="button" class="c-seg__opt' + (on ? " is-on" : "") + '"'
      + ' role="radio" aria-checked="' + (on ? "true" : "false") + '" tabindex="' + (on ? "0" : "-1") + '"'
      + " " + attr + '="' + esc(value) + '">'
      + (on ? icon("check", 13) : "") + "<span>" + label + "</span>"
      + (count == null ? "" : '<span class="c-seg__n">' + count + "</span>")
      + "</button>";
  }
  function bindSeg(root, onPick) {
    if (!root) return;
    const btns = Array.prototype.slice.call(root.querySelectorAll('[role="radio"]'));
    const mark = (b, focus) => {
      btns.forEach((x) => {
        const on = x === b;
        x.setAttribute("aria-checked", on ? "true" : "false");
        x.tabIndex = on ? 0 : -1;
        x.classList.toggle("is-on", on);
        if (on && !x.querySelector("svg")) x.insertAdjacentHTML("afterbegin", icon("check", 13));
        if (!on) { const sv = x.querySelector("svg"); if (sv) sv.remove(); }
      });
      if (focus) b.focus();
    };
    btns.forEach((b) => {
      b.onclick = () => { mark(b, false); onPick(b); };
      b.onkeydown = (e) => {
        const i = btns.indexOf(b);
        let n = -1;
        if (e.key === "ArrowRight" || e.key === "ArrowDown") n = (i + 1) % btns.length;
        else if (e.key === "ArrowLeft" || e.key === "ArrowUp") n = (i - 1 + btns.length) % btns.length;
        else if (e.key === "Home") n = 0;
        else if (e.key === "End") n = btns.length - 1;
        if (n < 0) return;
        e.preventDefault();
        mark(btns[n], true);
        onPick(btns[n]);
      };
    });
  }
  /* 考点大类（词法 / 动词 / 从句 / 特殊句式）——目录分组不变，pill 只做筛选 */
  function bucketOf(cat) {
    const c = String(cat || "");
    if (c.indexOf("特殊句式") === 0 || c.indexOf("句式") === 0) return "特殊句式";
    if (c.indexOf("词法") === 0) return "词法";
    if (c.indexOf("动词") === 0) return "动词";
    if (c.indexOf("从句") === 0) return "从句";
    return "其他";
  }

  /* ---------- 目录（CEFR 筛选 + 分组） ---------- */
  const VIEWS = [
    { m: "g", label: "语法教程", ic: "book" },
    { m: "l", label: "长难句拆解", ic: "grad" },
    { m: "r", label: "语法速查", ic: "search" },
  ];
  let focusNext = "";   // keyboard: return focus to the newly selected option after a re-render
  function flushFocus() {
    if (!focusNext) return;
    const t = document.querySelector(focusNext);
    if (t) { focusNext = ""; t.focus(); }
  }
  function renderList() {
    const curView = refMode ? "r" : lsMode ? "l" : "g";
    app.innerHTML = '<div class="page-head"><h1>语法教程</h1>'
      + '<div class="sub">浙江专升本考纲全覆盖 · 先读后练 · 少量多频，一天一篇</div></div>'
      + '<div class="c-seg c-seg--views" id="lsTabs" role="radiogroup" aria-label="教程视图">'
      + VIEWS.map((v) => segOpt(curView === v.m, "data-m", v.m, v.label)).join("")
      + "</div>"

      + (!lsMode && !refMode
        ? '<a class="card card-pad quick-card tut-promo" href="/pronounce">'
          + '<span class="q-ic tone-red">' + icon("mic", 19) + "</span>"
          + '<span class="grow"><span class="q-t">发音训练 · 单词跟读 + 44 音素表</span><span class="q-s">口语教程：麦克风 5 级评分，读到 3 级算过</span></span>'
          + icon("chevR", 16) + "</a>"
        : "")
      + '<div id="bandZone" class="tut-bandzone"></div>'
      + '<div id="listZone">' + skeletonCards(4, 76) + "</div>";
    bindSeg($("lsTabs"), (b) => {
      lsMode = b.dataset.m === "l"; refMode = b.dataset.m === "r";
      focusNext = '#lsTabs [aria-checked="true"]';
      sfx.play("tap"); renderList();
    });
    flushFocus();
    if (lsMode) { renderLongList(); return; }
    if (refMode) { renderRef(); return; }
    apiGet("/api/grammar/tutorials").then((d) => {
      const counts = {};
      d.tutorials.forEach((t) => { const b = bandOf(t.cefr) || "B1"; counts[b] = (counts[b] || 0) + 1; });
      renderBands(counts, d.tutorials.length);
      renderTutorialList(d);
      // URL ?open=id 直达（练习页"看对应教程"）
      const want = new URLSearchParams(location.search).get("open");
      if (want) {
        openLesson(parseInt(want, 10));
        // 打开后立刻去掉 ?open，否则点"目录"返回时又会自动打开，退不出去
        history.replaceState(null, "", location.pathname);
      }
    }).catch((e) => { $("listZone").innerHTML = emptyState("alert", "加载失败", e.message); });
  }

  /* CEFR 分段控件（带各档数量） */
  function renderBands(counts, total) {
    const zone = $("bandZone");
    if (!zone) return;
    zone.innerHTML = '<div class="c-seg" id="bandSeg" role="radiogroup" aria-label="按 CEFR 等级筛选">'
      + CEFR_BANDS.map((b) => {
        const n = b.key ? (counts[b.key] || 0) : total;
        return segOpt(band === b.key, "data-b", b.key, b.label + " · ", n);
      }).join("")
      + "</div>";
    bindSeg($("bandSeg"), (b) => {
      band = b.dataset.b;
      focusNext = '#bandSeg [aria-checked="true"]';
      sfx.play("tap"); renderList();
    });
    flushFocus();
  }

  /* 目录列表：大类 pill 筛选 + 原有分组卡片 */
  function renderTutorialList(d) {
    const all = d.tutorials || [];
    const list = all.filter((t) => {
      if (band && bandOf(t.cefr) !== band) return false;
      if (catFilter && bucketOf(t.category) !== catFilter) return false;
      return true;
    });
    const groups = {};
    list.forEach((t) => { const c = t.category || "其他"; (groups[c] = groups[c] || []).push(t); });
    const cats = Object.keys(groups).sort((a, b) => {
      const ia = CAT_ORDER.indexOf(a), ib = CAT_ORDER.indexOf(b);
      return (ia < 0 ? 99 : ia) - (ib < 0 ? 99 : ib);
    });
    const doneN = all.filter((t) => isDone(t.id)).length;
    const buckets = CAT_ORDER.filter((b) => all.some((t) => bucketOf(t.category) === b));
    if (all.some((t) => bucketOf(t.category) === "其他")) buckets.push("其他");

    let html = "";
    if (buckets.length > 1) {
      html += '<div class="chips tut-cats" id="catPills" role="group" aria-label="按考点大类筛选">'
        + '<button type="button" class="chip" data-c="" aria-pressed="' + (catFilter ? "false" : "true") + '">全部</button>'
        + buckets.map((b) => '<button type="button" class="chip" data-c="' + esc(b) + '" aria-pressed="' + (catFilter === b ? "true" : "false") + '">' + esc(b) + "</button>").join("")
        + "</div>";
    }
    html += '<div class="card card-pad tut-progress">'
      + '<div class="tut-progress__row"><span class="tut-progress__lab">学习进度</span>'
      + '<span class="tut-progress__num">' + doneN + " / " + all.length + " 篇</span></div>"
      + '<div class="goal-bar" role="progressbar" aria-valuenow="' + doneN + '" aria-valuemin="0" aria-valuemax="' + all.length + '" aria-label="学习进度">'
      + '<div class="goal-fill" style="width:' + (all.length ? doneN / all.length * 100 : 0) + '%"></div></div></div>';

    if (!list.length) html += emptyState("search", "没有匹配", "");

    cats.forEach((c) => {
      const cm = catMeta(c);
      html += '<div class="cat-head">'
        + '<span class="cat-dot tone-' + cm[1] + '">' + icon(cm[0], 12) + "</span>"
        + '<span class="cat-head__txt">' + esc(c) + " · " + groups[c].length + " 篇</span></div>"
        + '<div class="grid stagger">';
      groups[c].forEach((t) => {
        const best = exBest(t.id);
        const done = isDone(t.id);
        html += '<button type="button" class="card tut-item' + (done ? " done-card" : "") + '" data-id="' + t.id + '">'
          + catBadge(t.category, done)
          + '<span class="grow"><span class="t-title">' + esc(t.title) + "</span>"
          + '<span class="t-meta">' + cefrPill(t.cefr)
          + "约 " + t.est_minutes + " 分钟" + (done ? " · 已读完" : "") + (reviewCount(t.id) ? ' <span class="pill red">待复习 ' + reviewCount(t.id) + "</span>" : "")
          + (["0", "-1"].indexOf(store.get("tut_mastery_" + t.id, "x")) >= 0 ? ' <span class="pill red">待复习</span>' : "")
          + "</span></span>"
          + '<span class="tut-item__chev">' + icon("chevR", 16) + "</span></button>";
      });
      html += "</div>";
    });
    $("listZone").innerHTML = html;
    document.querySelectorAll("#catPills .chip").forEach((c) => {
      c.onclick = () => {
        catFilter = c.dataset.c || "";
        focusNext = '#catPills [aria-pressed="true"]';
        sfx.play("tap"); renderList();
      };
    });
    document.querySelectorAll(".tut-item").forEach((el) => {
      el.onclick = () => openLesson(parseInt(el.dataset.id, 10));
    });
    flushFocus();
  }

  /* ---------- 长难句拆解（刘晓燕式：主干→从句→考点） ---------- */
  function renderLongList() {
    apiGet("/api/grammar/long-sentences").then((d) => {
      $("bandZone").innerHTML = "";
      let html = '<div class="card card-pad mb14"><div class="ls-intro">刘晓燕式长难句：'
        + '不背术语，先把「主干」抓出来，再一层层加从句。句子越长，越要先找主谓。</div></div>';
      d.sentences.forEach((s) => {
        html += '<button type="button" class="card card-pad mb10 ls-card" data-id="' + s.id + '">'
          + '<span class="ls-card__top"><span class="pill ' + (s.level === "高级" ? "red" : s.level === "中级" ? "blue" : "green") + '">' + esc(s.level) + "</span>"
          + '<span class="fs12 faint">' + s.parts.length + " 层拆解 · " + s.points.length + " 个考点</span></span>"
          + '<span class="ls-sent mt8">' + esc(s.sentence) + "</span>"
          + '<span class="ls-cn dim mt4">' + esc(s.cn) + "</span></button>";
      });
      $("listZone").innerHTML = html;
      document.querySelectorAll(".ls-card").forEach((el) => {
        el.onclick = () => openLong(parseInt(el.dataset.id, 10), d.sentences);
      });
    }).catch((e) => { $("listZone").innerHTML = emptyState("alert", "长难句加载失败", e.message); });
  }
  function openLong(id, all) {
    const s = all.find((x) => x.id === id);
    if (!s) return;
    app.innerHTML = skeletonCards(3, 80);
    let parts = "";
    s.parts.forEach((p, i) => {
      parts += '<div class="ls-part"><span class="ls-part-n">' + (i + 1) + "</span>"
        + '<div class="grow"><div class="ls-part-role ' + (i === 0 ? "ok-t" : "dim") + '">' + esc(p.role) + "</div>"
        + '<div class="ls-p-en mt4">' + esc(p.en) + "</div>"
        + '<div class="ls-p-cn dim">' + esc(p.cn) + "</div>"
        + '<div class="ls-p-point">' + icon("bulb", 12) + " " + esc(p.point) + "</div></div></div>";
    });
    app.innerHTML =
      '<div class="flex-between flex-wrap mb14"><button class="btn btn-ghost" id="lsBack">' + icon("chevL", 15) + "长难句列表</button>"
      + '<span class="pill ' + (s.level === "高级" ? "red" : s.level === "中级" ? "blue" : "green") + '">' + esc(s.level) + "</span></div>"
      + '<div class="card card-pad mb14"><div class="ls-lab">原句（点听）</div>'
      + '<div class="ls-sent mt6 ls-sent--lead">' + esc(s.sentence) + "</div>"
      + '<div class="ls-cn mt4">' + esc(s.cn) + "</div>"
      + '<div class="btn-row mt10"><button class="btn btn-ghost" id="lsListen">' + icon("volume", 14) + "听整句</button>"
      + '<button class="btn btn-ghost" id="lsSlow">' + icon("headphones", 14) + "慢速</button></div></div>"
      + '<div class="card card-pad mb14"><div class="card-title">' + icon("grad", 15) + "主干（先抓这个）</div>"
      + '<div class="ls-stem mt6">' + esc(s.stem) + "</div></div>"
      + '<div class="card card-pad"><div class="card-title">' + icon("layers", 15) + "一层层拆解</div>" + parts
      + '<div class="ls-points mt12">' + icon("award", 14) + " 考点：" + s.points.map(esc).join(" · ") + "</div></div>";
    $("lsBack").onclick = () => { sfx.play("tap"); lsMode = true; renderList(); };
    $("lsListen").onclick = () => { speak(s.sentence); sfx.play("tap"); };
    $("lsSlow").onclick = () => { speak(s.sentence, { rate: "-30%" }); sfx.play("tap"); };
    warmTts([s.sentence]);
    window.scrollTo({ top: 0 });
  }

  /* ---------- 阅读器 ---------- */

  /* ---------- 要点智能排版：编号列表 / 定义行 / 口诀·判定·常考高亮，告别一坨字 ---------- */
  const RULE_CALLOUTS = [
    { re: /口诀/, tone: "key", label: "口诀" },
    { re: /判定|判断技巧/, tone: "tip", label: "判定" },
    { re: /常考/, tone: "hot", label: "常考" },
    { re: /实战提醒|注意|别踩/, tone: "warn", label: "注意" },
  ];
  function ruleLi(num, body) {
    let html = '<div class="tut-li"><span class="tut-li-n">' + esc(num) + "</span><span class='tut-li-b'>";
    const m = body.match(/^([^：:]{1,24})[：:]([\s\S]*)$/);
    if (m) {
      html += '<span class="tut-li-pattern">' + esc(m[1]) + "</span>";
      // 行尾英文例句单独提亮（如 "…。Birds fly."）
      const em = m[2].match(/^(.*?。\s*)([A-Z][^。]*[.!?]?)$/);
      if (em && em[2].length > 2 && /[a-z]/.test(em[2])) {
        html += esc(em[1]) + '<span class="tut-li-en">' + esc(em[2]) + "</span>";
      } else {
        html += esc(m[2]);
      }
    } else {
      html += esc(body);
    }
    return html + "</span></div>";
  }
    function renderRuleText(text) {
    const lines = String(text || "").split(/\r?\n/).map((s) => s.trim()).filter(Boolean);
    if (!lines.length) return "";
    return lines.map((ln) => {
      // 口诀/判定/常考/注意 等关键词行优先 → 高亮提示卡（即使带编号，如 ⑥判定方法）
      for (let k = 0; k < RULE_CALLOUTS.length; k++) {
        if (RULE_CALLOUTS[k].re.test(ln)) {
          return '<div class="tut-callout ' + RULE_CALLOUTS[k].tone + '"><span class="tc-tag">' + RULE_CALLOUTS[k].label + "</span>" + esc(ln) + "</div>";
        }
      }
      const nm = ln.match(/^([①-⑳])\s*(.*)$/);
      if (nm) return ruleLi(nm[1], nm[2]);
      const dm = ln.match(/^(\d{1,2})[.、]\s*(.*)$/);
      if (dm) return ruleLi(dm[1], dm[2]);
      const df = ln.match(/^([^：:]{2,16})[：:](.+)$/);
      if (df) return '<div class="tut-def"><b>' + esc(df[1]) + "</b><span>" + esc(df[2]) + "</span></div>";
      return '<div class="tut-p">' + esc(ln) + "</div>";
    }).join("");
  }

function openLesson(id) {
    currentTutId = id;
    focusNext = "";
    app.innerHTML = skeletonCards(4, 90);
    apiGet("/api/grammar/tutorials/" + id + "/lesson").then(async (d) => {
      let followRec = {}, followLocked = false;   // 跟做记录：焊死回显用
      try { const fr = await apiGet("/api/grammar/tutorials/" + id + "/follow-records");
        if (fr && fr.done) { followLocked = true; (fr.records || []).forEach((r) => { followRec[r.card_idx] = r; }); } } catch (e) {}
      const rp = document.createElement("div");
      rp.className = "read-progress"; rp.id = "readProg";
      document.body.appendChild(rp);
      let body = "";
      let legendOnce = false;   // 例句成分色图例: 每教程页只出一次
      const dynList = [];   // gramviz 动态演示卡(渲染占位, 绑定阶段初始化动画)
      d.cards.forEach((c, ci) => {
        // 取消进入教程的单独引导：跳过「开场(hook)」「拆骨架(model)」，直达正文
        if (c.type === "hook" || c.type === "model") return;
        // CEO 拍板(2026-09): 取消教程内全部题目练习 —— 自测/跟做/回译卡一律不渲染, 练习引流到练习区
        if (c.type === "selfcheck" || c.type === "follow" || c.type === "produce") return;
        if (c.type === "dyn") {
          // gramviz 动态演示: 规则动起来(全覆盖)
          body += '<div class="gv-zone" data-di="' + dynList.length + '">'
            + (window.Gramviz ? Gramviz.html(c) : "") + "</div>";
          dynList.push(c);
        } else if (c.type === "formula") {
          body += '<div class="tut-formula">' + icon("zap", 16) + "公式骨架"
            + '<div class="tf-main">' + esc(c.text) + "</div></div>";
        } else if (c.type === "section") {
          body += '<div class="tut-section-h"><span class="sec-num">' + esc(c.num) + "</span>" + esc(c.title) + "</div>";        } else if (c.type === "rule") {
          body += '<div class="tut-rule' + (speedMode ? " hidden" : "") + '" data-kind="text"><div class="tut-rule-h">' + icon("book", 13) + "要点</div>" + renderRuleText(c.content) + "</div>";
        } else if (c.type === "example") {
          // V3 例句: en 拆词块(点词单听), 喇叭播整句时词块逐词点亮(听读联动); 考点词(hl)标金
          // 2026-09 成分色: 例句带 roles(简单句 AI 标注)时非考点词按 主/谓/宾/表/修饰 五色区分
          const hlN = (c.hl || []).join(" ").toLowerCase().replace(/[^a-z' -]/g, " ").split(/\s+/).filter(Boolean);
          const wlist = String(c.en || "").trim().split(/\s+/);
          const hasRoles = Array.isArray(c.roles) && c.roles.length === wlist.length && wlist.length > 1;
          if (hasRoles && !legendOnce) {          // 该教程页第一张成分色例句卡前出图例
            body += '<div class="tut-legend">句子成分色: <i class="lg-S">主语</i><i class="lg-V">谓语</i><i class="lg-O">宾语</i><i class="lg-P">表语</i><i class="lg-Z">修饰</i></div>';
            legendOnce = true;
          }
          const words = wlist.map((w, i) => {
            const n = w.toLowerCase().replace(/[^a-z'’-]/g, "");
            let cls = "tut-w";
            if (hlN.indexOf(n) >= 0) cls += " hl";            // 考点词金标优先
            else if (hasRoles) cls += " ro-" + c.roles[i];    // 成分色(简单句已标注)
            return '<button type="button" class="' + cls + '" data-w="' + esc(w) + '">' + esc(w) + "</button>";
          });
          body += '<div class="tut-example"><div class="grow"><div class="te-en">' + words.join(" ") + "</div>"
            + (c.cn ? '<div class="te-cn">' + esc(c.cn) + "</div>" : "")
            + (c.note ? '<div class="te-note">' + icon("bulb", 12) + " " + esc(c.note) + "</div>" : "") + "</div>"
            + '<button class="icon-btn listen-ex" data-t="' + esc(c.en) + '" title="听整句 · 词块跟着亮">'
            + icon("volume", 15) + "</button></div>";
        } else if (c.type === "pitfall") {
          body += '<div class="tut-pitfall">' + icon("alert", 15) + "坑 · " + esc(c.content) + "</div>";
        } else if (c.type === "mistake") {
          body += '<div class="tut-mistake"><div class="tm-t">常见错误 · 先猜错在哪</div>'
            + '<div class="tm-wrong">' + icon("x", 14) + " " + esc(c.wrong) + "</div>"
            + '<button class="btn btn-ghost tm-reveal" data-ci="' + ci + '">' + icon("eye", 13) + "错哪了？</button>"
            + '<div class="tm-right hidden" data-ans="' + ci + '">' + icon("check", 14) + " " + esc(c.right) + "</div>"
            + '<div class="tm-why hidden" data-ans="' + ci + '">' + esc(c.why) + "</div></div>";
        } else if (c.type === "selfcheck") {
          body += '<div class="tut-selfcheck" data-ci="' + ci + '">'
            + '<div class="ts-q">' + icon("bulb", 14) + "自测 · " + esc(c.q) + "</div>"
            + '<div class="ts-a hidden-row"><span class="pill green">答案：' + esc(c.a) + "</span>"
            + (c.why ? '<div class="fs12 dim mt6">' + esc(c.why) + "</div>" : "") + "</div>"
            + '<button class="btn btn-ghost ts-btn" style="margin-top:8px">' + icon("eye", 13) + "看答案</button></div>";
        } else if (c.type === "hook") {
          body += '<div class="tut-coach tut-hook" data-ci="' + ci + '">'
            + '<div class="tc-head"><span class="pill red">' + icon("heart", 12) + ' 开场 · 这节其实很简单</span></div>'
            + (c.story ? '<div class="tc-line tc-scene">' + esc(c.story) + '</div>' : '')
            + (c.from ? '<div class="tc-line tc-from">' + icon('check', 12) + ' 你已经会：' + esc(c.from) + '</div>' : '')
            + (c.promise ? '<div class="tc-line tc-promise">' + icon('flag', 12) + ' 看完这节你会：' + esc(c.promise) + '</div>' : '')
            + '<button class="btn btn-primary" id="hookStart' + ci + '">' + icon('play', 13) + '开始学</button></div>';
        } else if (c.type === "model") {
          body += '<div class="tut-coach tut-model">'
            + '<div class="tc-head"><span class="pill blue">' + icon('layers', 12) + ' 拆骨架 · 人话模型</span></div>'
            + (c.analogy ? '<div class="tc-line tc-analogy">' + esc(c.analogy) + '</div>' : '')
            + (c.skeleton ? '<div class="tut-formula" style="margin:10px 0 0"><span>拼装机模板</span><div class="tf-main">' + esc(c.skeleton) + '</div></div>' : '')
            + (c.mnemonic ? '<div class="tc-mn">' + icon('zap', 12) + ' 口诀：' + esc(c.mnemonic) + '</div>' : '')
            + '</div>';
        } else if (c.type === "follow") {
                    const _frec = followRec[ci];
          if (followLocked && _frec) {
            body += '<div class="tut-coach tut-follow" data-ci="' + ci + '">'
              + '<div class="tc-head"><span class="pill green">' + icon("lock", 12) + ' 跟做 · 已锁定</span></div>'
              + '<div class="tc-line tc-q">' + esc(c.q) + '</div>'
              + '<div class="tc-line ' + (_frec.correct ? "ok-t" : "bad-t") + '">你的答案：' + esc(_frec.picked || "(未作答)")
              + (_frec.correct ? " ✓ 答对" : " · 正确答案：" + esc(c.answer || "")) + '</div>'
              + (c.why ? '<div class="fb-row">' + esc(c.why) + '</div>' : '')
              + '</div>';
          } else {
          body += '<div class="tut-coach tut-follow" data-ci="' + ci + '">'
            + '<div class="tc-head"><span class="pill green">' + icon('pencil', 12) + ' 跟做 · 立刻上手</span></div>'
            + '<div class="tc-line tc-q">' + esc(c.q) + '</div>'
            + (c.fill
              ? '<div class="flex" style="gap:8px"><input class="input" id="followInp' + ci + '" placeholder="填入答案" autocomplete="off" spellcheck="false" style="flex:1"><button class="btn btn-primary" id="followGo' + ci + '">' + icon('check', 13) + '提交</button><button class="btn btn-ghost" id="followHint' + ci + '">' + icon('bulb', 13) + '提示</button></div>'
              : '<div class="opt-list" id="followOpts' + ci + '">' + Object.keys(c.options || {}).map((k) => '<button class="opt" data-k="' + esc(k) + '"><span class="o-key">' + esc(k) + '</span><span>' + esc(c.options[k]) + '</span></button>').join('') + '</div>')
            + '<div id="followFb' + ci + '"></div></div>';
          }
        } else if (c.type === "produce") {
          body += '<div class="tut-coach tut-produce" data-ci="' + ci + '">'
            + '<div class="tc-head"><span class="pill gold">' + icon('award', 12) + ' 回译 · 检验真会</span></div>'
            + '<div class="tc-line tc-cn">' + esc(c.cn) + '</div>'
            + '<div class="flex" style="gap:8px">'
            + '<input class="input" id="produceInp' + ci + '" placeholder="写出英文" autocomplete="off" spellcheck="false" style="flex:1">'
            + '<button class="btn btn-primary" id="produceGo' + ci + '">' + icon('check', 13) + '检查</button>'
            + '<button class="btn btn-ghost" id="produceHint' + ci + '">' + icon('bulb', 13) + '提示</button></div>'
            + '<div id="produceFb' + ci + '"></div></div>';
        } else if (c.type === "sentence") {
          /* 造句引导(2026-09): build 词块重组 / fill 挖词填空 / write AI 自由造句 */
          if (c.mode === "build") {
            body += '<div class="tut-coach tut-sentence sb-build" data-ci="' + ci + '" data-ans="' + esc(c.answer || "") + '">'
              + '<div class="tc-head"><span class="pill blue">' + icon("pencil", 12) + " 造句引导 · 拼出这句</span></div>"
              + '<div class="tc-cn">' + esc(c.cn || "") + "</div>"
              + '<div class="sb-wbank">' + c.tokens.map((t, i) => '<button type="button" class="chip mini sb-w" data-i="' + i + '">' + esc(t) + "</button>").join("") + "</div>"
              + '<div class="sb-ans"></div>'
              + '<div class="btn-row tut-btnrow">'
              + '<button class="btn btn-primary mini sb-check">' + icon("check", 13) + "检查</button>"
              + '<button class="btn btn-ghost mini sb-clear">' + icon("refresh", 13) + "重来</button>"
              + '<button class="btn btn-ghost mini sb-reveal hidden">看答案</button></div>'
              + '<div class="sb-fb"></div></div>';
          } else if (c.mode === "fill") {
            body += '<div class="tut-coach tut-sentence sb-fill" data-ci="' + ci + '" data-ans="' + esc(c.answer || "") + '" data-full="' + esc(c.full || "") + '">'
              + '<div class="tc-head"><span class="pill blue">' + icon("pencil", 12) + " 造句引导 · 填回这个词</span></div>"
              + '<div class="sb-line">' + esc(c.masked || "") + "</div>"
              + '<div class="sb-opts">' + c.options.map((o, i) => '<button type="button" class="chip mini sb-opt" data-o="' + esc(o) + '">' + esc(o) + "</button>").join("") + "</div>"
              + '<div class="sb-fb"></div></div>';
          } else if (c.mode === "write") {
            body += '<div class="tut-coach tut-sentence sb-write" data-ci="' + ci + '" data-cn="' + esc(c.cn || "") + '" data-topic="' + esc(c.topic || "") + '" data-ref="' + esc(c.reference || "") + '">'
              + '<div class="tc-head"><span class="pill gold">' + icon("pencil", 12) + " 造句 · 用英语写出来</span></div>"
              + '<div class="tc-cn">' + esc(c.cn || "") + "</div>"
              + (c.topic ? '<div class="fs12 faint mt4">用上考点：' + esc(c.topic) + "</div>" : "")
              + '<textarea class="input sb-write-inp" rows="2" placeholder="用英语把这句话写出来…" autocomplete="off" spellcheck="false"></textarea>'
              + '<div class="btn-row tut-btnrow">'
              + '<button class="btn btn-primary mini sb-judge">' + icon("sparkles", 13) + "AI 批改</button>"
              + '<button class="btn btn-ghost mini sb-ref hidden">' + icon("eye", 13) + "参考句</button></div>"
              + '<div class="sb-fb"></div></div>';
          }
        } else if (c.type === "wrap") {
          body += '<div class="tut-coach tut-wrap">'
            + '<div class="tc-head"><span class="pill gold">' + icon('flag', 12) + ' 收网 · 一张图带走</span></div>'
            + '<div class="tc-summary">' + esc(c.summary) + '</div>'
            + (c.review ? '<div class="tc-review">' + icon('refresh', 12) + ' ' + esc(c.review) + '</div>' : '')
            + '<div class="tc-mastery"><span class="tut-mastery__lab">这节你感觉？</span>'
            + '<button class="btn btn-ghost" data-m="1">' + icon('check', 13) + '会了</button>'
            + '<button class="btn btn-ghost" data-m="0">' + icon('eye', 13) + '模糊</button>'
            + '<button class="btn btn-ghost" data-m="-1">' + icon('x', 13) + '不会</button></div></div>';
        } else {
          body += '<div class="tut-text' + (speedMode ? " hidden" : "") + '" data-kind="text">' + esc(c.content) + "</div>";
        }
      });
      app.innerHTML =
        '<div class="l-reading tut-reader">'
        + '<div class="tut-tools">'
        + '<button class="btn btn-ghost" id="backBtn">' + icon("chevL", 15) + "目录</button>"
        + '<div class="tut-tools__right">'
        + '<button class="btn btn-ghost" id="speedBtn">' + icon("eye", 15) + (speedMode ? "看全文" : "速览模式") + "</button>"
        + '<button class="btn btn-ghost" id="aiBtn">' + icon("sparkles", 15) + "AI 讲解</button>"
        + "</div></div>"
        + '<article class="card card-pad tut-lesson">'
        + '<div class="tut-lesson__meta"><span class="pill gold">' + esc(d.category) + "</span>" + cefrPill(d.cefr)
        + '<span class="pill">' + d.stats.cards + " 张知识卡</span>"
        + '<span class="pill">约 ' + d.est_minutes + " 分钟</span></div>"
        + '<h1 class="tut-lesson__title">' + esc(d.title) + "</h1>"
        + '<div id="pracZone"></div>'
        + '<div id="aiZone"></div>'
        + "<div id='lessonBody' class='tut-body'>" + body + "</div>"
        + '<div id="exZone" class="mt26"></div>'
        + '<div class="tut-finish">'
        + '<a class="btn btn-primary btn-lg btn-block tut-finish__go" id="goPractice" style="display:none">'
        + icon("target", 16) + " 出门练：这个考点先打 5 题</a>"
        + '<button class="btn btn-lg tut-finish__done" id="doneBtn">' + icon("check", 17)
        + (isDone(d.id) ? "再读一遍，温故知新" : "读完了，打卡") + "</button></div>"
        + "</article>"
        + '<div class="card card-pad mt14" id="askCard"><div class="tut-ask__lead">' + icon("sparkles", 13)
        + " 还是没懂？让 AI 换个讲法：</div>"
        + '<div class="chips">'
        + '<button class="chip" data-s="plain">' + icon("bulb", 12) + " 大白话再讲一遍</button>"
        + '<button class="chip" data-s="example">' + icon("sun", 12) + " 举个日常例子</button>"
        + '<button class="chip" data-s="compare">' + icon("layers", 12) + " 和易混点对比</button>"
        + "</div><div id='aiZone2' class='mt10'></div></div>"
        + "</div>";

  /* 例句高亮：把在练的语法结构用 <mark> 标出来，一眼看到"这句话在练哪里" */
  function hlEn(en, hl) {
    let out = esc(en);
    (hl || []).forEach((h) => {
      if (!h) return;
      const plain = esc(h);
      out = out.split(plain).join("<mark>" + plain + "</mark>");
    });
    return out;
  }

      $("backBtn").onclick = () => { cleanup(); renderList(); };
      $("speedBtn").onclick = () => {
        speedMode = !speedMode; store.set("tutSpeed", speedMode ? "1" : "0");
        document.querySelectorAll('[data-kind="text"]').forEach((x) => x.classList.toggle("hidden", speedMode));
        $("speedBtn").innerHTML = icon("eye", 15) + (speedMode ? "看全文" : "速览模式");
      };
      // V3 例句听读联动: 词块点亮跟读 + 点词单听
      document.querySelectorAll("#lessonBody .tut-example").forEach((box) => {
        const ws = box.querySelectorAll(".tut-w");
        let litT = null;
        const resetLit = () => { ws.forEach((x) => x.classList.remove("lit")); };
        box.querySelectorAll(".listen-ex").forEach((b) => {
          b.onclick = () => {
            sfx.play("tap");
            resetLit();
            speak(b.dataset.t, {
              onEnd: () => { resetLit(); box.querySelectorAll(".listen-ex").forEach((x) => x.classList.remove("playing")); },
            });
            box.querySelectorAll(".listen-ex").forEach((x) => x.classList.add("playing"));
            let i = 0;
            litT = setInterval(() => {
              if (i >= ws.length) { clearInterval(litT); return; }
              ws[i].classList.add("lit");
              i++;
            }, 240);
          };
        });
        ws.forEach((w) => {
          w.onclick = () => { speak(w.dataset.w); sfx.play("tap"); };
        });
      });
      // gramviz 动态演示初始化(每篇一张 dyn 卡, 动画在卡内自启/可控)
      document.querySelectorAll("#lessonBody .gv-zone").forEach((z) => {
        const card = dynList[+z.dataset.di];
        if (card && z.firstElementChild && window.Gramviz) Gramviz.init(z.firstElementChild, card);
      });
      // 避坑揭示: 先猜错在哪 → 点开正确答案与原因
      document.querySelectorAll(".tm-reveal").forEach((b) => {
        b.onclick = () => {
          const ci = b.dataset.ci;
          const pair = document.querySelectorAll('[data-ans="' + ci + '"]');
          pair.forEach((x) => x.classList.remove("hidden"));
          b.remove();
          sfx.play("tap");
        };
      });
      // U1 出门练成绩回写: 30 分钟内打过本考点 → 顶部横幅(全对/有错两态), 错题一键去清
      try {
        const pp = JSON.parse(store.get("tut_prac", "null"));
        const pz = $("pracZone");
        if (pp && pp.ts && pz && Date.now() - pp.ts < 30 * 60 * 1000 && pp.cat) {
          const preA = (pp.cat || "").slice(0, 4), preB = (d.category || "").slice(0, 4);
          const match = pp.cat === d.category || preA === preB || (preA && preB && (pp.cat.startsWith(preB) || d.category.startsWith(preA)));
          if (match) {
            const ok = (pp.accuracy || 0) >= 80;
            pz.innerHTML = '<div class="fb-panel mb14 prac-fb ' + (ok ? "is-ok" : "is-warn") + '">'
              + '<div class="tut-pracfb__row">'
              + '<span class="q-ic ' + (ok ? "tone-green" : "tone-gold") + ' tut-pracfb__ic">' + icon(ok ? "check" : "target", 16) + "</span>"
              + '<span class="grow fs13">刚出门练过本考点：答对 <b class="num ok-t">' + pp.correct + "</b> / " + pp.total + " · 正确率 " + pp.accuracy + "%"
              + (pp.wrong > 0 ? ' · <span class="bad-t">错 ' + pp.wrong + ' 题</span>' : "") + "</span>"
              + (pp.wrong > 0 ? '<a class="btn btn-ghost" href="/wrongs?category=' + encodeURIComponent(d.category) + '">' + icon("rotate", 13) + " 清错题</a>" : "")
              + '<a class="btn btn-primary" href="/practice?tab=grammar&cat=' + encodeURIComponent(d.category) + '&mode=micro&auto=1&count=5">' + icon("play", 13) + " 再练 5 题</a>"
              + "</div></div>";
          }
        }
      } catch (e) {}
      // S7 出门练: 该考点在语法题库有对应题才显示(防开空卷), 点→练习区自动开 5 题
      const gp = $("goPractice");
      if (gp) {
        apiGet("/api/practice/grammar/categories").then((cd) => {
          const cats = cd.categories || [];
          const pre = (d.category || "").slice(0, 4);
          const hit = cats.some((c) => c === d.category || c.startsWith(pre) || (d.category && d.category.startsWith(c.slice(0, 4))));
          if (hit) {
            gp.style.display = "inline-flex";
            gp.href = "/practice?tab=grammar&cat=" + encodeURIComponent(d.category) + "&mode=micro&auto=1&count=5";
          }
        }).catch(() => {});
      }
      // S6 AI 追问: 大白话 / 日常例子 / 易混对比(style 变体, 单篇即点即答)
      document.querySelectorAll("#askCard .chip").forEach((ch) => {
        ch.onclick = async () => {
          const z = $("aiZone2");
          if (!z) return;
          ch.classList.add("active");
          z.innerHTML = '<div class="fb-panel">' + icon("sparkles", 14) + " AI 换个讲法中…</div>";
          try {
            const r = await apiPost("/api/ai/explain/grammar", { topic: d.title, context: d.category, style: ch.dataset.s });
            const text = r.explain || r.text || "";
            z.innerHTML = '<div class="fb-panel ai-panel">'
              + '<div class="ai-panel__head">' + icon("sparkles", 14) + " AI</div>"
              + '<div class="ai-panel__body">' + esc(text) + "</div></div>";
          } catch (e) { z.innerHTML = '<div class="fb-panel bad">' + esc(e.message || "AI 暂时不可用, 稍后再试") + "</div>"; }
        };
      });
      document.querySelectorAll(".tut-selfcheck").forEach((el) => {
        el.querySelector(".ts-btn").onclick = () => {
          const a = el.querySelector(".ts-a");
          a.classList.toggle("hidden-row");
          el.querySelector(".ts-btn").innerHTML = a.classList.contains("hidden-row") ? icon("eye", 13) + "看答案" : icon("check", 13) + "收起答案";
          sfx.play("tap");
        };
      });
      document.querySelectorAll(".tut-hook").forEach((el) => {
        const ci = el.dataset.ci;
        const start = el.querySelector("#hookStart" + ci);
        if (start) start.onclick = () => {
          sfx.play("tap");
          const nxt = el.nextElementSibling;
          if (nxt) nxt.scrollIntoView({ behavior: "smooth", block: "start" });
        };
      });
      document.querySelectorAll(".tut-follow").forEach((el) => {
        const ci = el.dataset.ci;
        const card = d.cards[parseInt(ci, 10)];
        if (!card) return;
        const fb = el.querySelector("#followFb" + ci);
        const showFb = (ok) => {
          fb.innerHTML = '<div class="fb-panel ' + (ok ? "good" : "bad") + ' mt8">'
            + '<div class="flex" style="font-weight:700">' + icon(ok ? "check" : "x", 14)
            + (ok ? " 跟做对了！" : " 正确答案：" + esc(card.answer)) + "</div>"
            + (card.why ? '<div class="fb-row">' + esc(card.why) + "</div>" : "") + "</div>";
          sfx.play(ok ? "correct" : "wrong");
        };
        if (card.fill) {
          const hintBtn = el.querySelector("#followHint" + ci);
          if (hintBtn) hintBtn.onclick = () => {
            fb.innerHTML = '<div class="fb-panel mt8">' + icon("bulb", 13) + " 提示：" + esc(card.hint || "照着上面刚讲的例句填") + "</div>";
            sfx.play("tap");
          };
          const go = el.querySelector("#followGo" + ci);
          if (go) go.onclick = () => {
            const inp = el.querySelector("#followInp" + ci);
            const v = normFill(inp.value);
            const ok = [card.answer].concat(card.accept || []).map(normFill).indexOf(v) >= 0;
            inp.disabled = true; go.disabled = true;
            followRec[ci] = { card_idx: parseInt(ci, 10), picked: v, correct: ok, answer: card.answer || "", explanation: card.why || "" };
            showFb(ok);
          };
        } else {
          el.querySelectorAll("#followOpts" + ci + " .opt").forEach((b) => {
            b.onclick = () => {
              el.querySelectorAll("#followOpts" + ci + " .opt").forEach((x) => {
                x.disabled = true;
                if (x.dataset.k === card.answer) x.classList.add("correct");
                else if (x.dataset.k === b.dataset.k) x.classList.add("wrong");
              });
              followRec[ci] = { card_idx: parseInt(ci, 10), picked: b.dataset.k, correct: b.dataset.k === card.answer, answer: card.answer || "", explanation: card.why || "" };
              showFb(b.dataset.k === card.answer);
            };
          });
        }
      });
      document.querySelectorAll(".tut-produce").forEach((el) => {
        const ci = el.dataset.ci;
        const card = d.cards[parseInt(ci, 10)];
        if (!card) return;
        const fb = el.querySelector("#produceFb" + ci);
        const inp = el.querySelector("#produceInp" + ci);
        const go = el.querySelector("#produceGo" + ci);
        const hint = el.querySelector("#produceHint" + ci);
        if (go) go.onclick = () => {
          const v = normFill(inp.value);
          const ok = [card.answer].map(normFill).indexOf(v) >= 0;
          inp.disabled = true; go.disabled = true;
          fb.innerHTML = '<div class="fb-panel ' + (ok ? "good" : "bad") + ' mt8">'
            + '<div class="flex" style="font-weight:700">' + icon(ok ? "check" : "x", 14)
            + (ok ? " 真会了！" : " 参考答案：" + esc(card.answer)) + "</div>"
            + (card.why ? '<div class="fb-row">' + esc(card.why) + "</div>" : "") + "</div>";
          sfx.play(ok ? "correct" : "wrong");
        };
        if (hint) hint.onclick = () => {
          fb.innerHTML = '<div class="fb-panel mt8">' + icon("bulb", 13) + " 提示：" + esc(card.hint || "用拼装机：主语 + 时态动词 + 其余") + "</div>";
          sfx.play("tap");
        };
      });
      document.querySelectorAll(".tut-wrap .tc-mastery button").forEach((b) => {
        b.onclick = () => {
          const m = b.dataset.m;
          store.set("tut_mastery_" + d.id, m);
          const msgs = { "1": "漂亮，明天复习见！", "0": "已记下「模糊」，明天自动安排复习", "-1": "别硬撑——把这篇再读一遍，或点 AI 讲解" };
          toast(msgs[m] || "", m === "1" ? "ok" : m === "-1" ? "err" : "gold");
          document.querySelectorAll(".tut-wrap .tc-mastery button").forEach((x) => x.classList.remove("active"));
          b.classList.add("active");
          sfx.play("tap");
        };
      });
      const _warm = [];
      document.querySelectorAll(".listen-ex").forEach((b) => { if (b.dataset.t) _warm.push(b.dataset.t); });
      warmTts(_warm);
      bindSentenceCards();

      $("doneBtn").onclick = () => {
        store.set("tut_done_" + d.id, "1");
        saveProgress(d.id, { done: true });   // 2026-11-25 进度上云
        // 永久保存跟做记录（焊死）
        if (Object.keys(followRec).length) {
          try { apiPost("/api/grammar/tutorials/" + d.id + "/follow-records",
            { records: Object.values(followRec), total: Object.keys(followRec).length }); } catch (e) {}
        }
        sfx.play("complete"); burstOn($("doneBtn"));
        toast("已打卡，这篇语法收入囊中", "ok");
        setTimeout(() => { cleanup(); renderList(); }, 800);
      };
      $("aiBtn").onclick = async () => {
        $("aiZone").innerHTML = '<div class="fb-panel mt14">' + icon("sparkles", 15) + " AI 正在梳理本节要点…</div>";
        try {
          const r = await apiPost("/api/ai/explain/grammar", { topic: d.title, context: d.category });
          const text = r.explain || r.explanation || r.text || r.answer || "";
          $("aiZone").innerHTML = '<div class="fb-panel mt14 ai-panel">'
            + '<div class="ai-panel__head">' + icon("sparkles", 15) + "AI 讲解</div>"
            + '<div class="ai-panel__body">' + esc(text) + "</div></div>";
        } catch (e) { $("aiZone").innerHTML = '<div class="fb-panel bad mt14">' + esc(e.message) + "</div>"; }
      };
      // CEO 拍板(2026-09): 取消教程内全部题目练习 —— 随堂练习区永久留空, 练习一律引流到练习区
      if ($("exZone")) $("exZone").innerHTML = "";
      window.addEventListener("scroll", onScroll);
      window.scrollTo({ top: 0 });
      // 取消进入教程的自动带教弹层（用户要求直达主教材页）
    }).catch((e) => {
      // 教程 id 失效（题库调整后）→ 回目录，不白屏也不卡死
      toast("这篇教程暂时找不到了，已回到目录", "err");
      history.replaceState(null, "", location.pathname);
    
  renderList();
    });
  }
  function onScroll() {
    const rp = $("readProg");
    if (!rp) return;
    const h = document.documentElement;
    const pct = h.scrollTop / Math.max(1, h.scrollHeight - h.clientHeight) * 100;
    rp.style.width = pct + "%";
  }
  function cleanup() {
    window.removeEventListener("scroll", onScroll);
    const rp = $("readProg"); if (rp) rp.remove();
  }

  /* ---------- 随堂练习（一题一屏 · 即时判对错 · 连胜 · 解析口诀） ---------- */
  /* ---------- 做题痕迹：已完成的随堂练习永久回显（答案 + 解析，焊死不可改） ---------- */
  function renderExLocked(d, rec) {
    const recMap = {};
    (rec.records || []).forEach((r) => { recMap[r.q_idx] = r; });
    const score = rec.score || 0, total = rec.total || (d.exercises || []).length;
    let html = '<div class="card card-pad">'
      + '<div class="flex-between mb12"><span class="pill gold">' + icon("lock", 13) + " 已完成的练习 · 永久锁定</span>"
      + '<span class="fs13 dim">' + score + " / " + total + " 题 · 正确率 " + Math.round(score / (total || 1) * 100) + "%</span></div>"
      + '<div class="fs12 dim" style="line-height:1.8;margin-bottom:10px">' + icon("eye", 13) + " 你的答题痕迹已焊死，回看答案与解析复习用（不可修改/重做）</div>";
    (d.exercises || []).forEach((q, i) => {
      const r = recMap[i];
      const picked = r ? String(r.picked || "") : "(未作答)";
      const correct = r ? !!r.correct : false;
      html += '<div class="ex-trace-q">'
        + '<div class="flex-between mb6"><span class="pill ' + (correct ? "green" : "red") + '">第 ' + (i + 1) + " 题 " + (correct ? "✓ 答对" : "✗ 答错") + '</span>'
        + '<span class="fs12 dim">你的答案：' + esc(picked) + (correct ? "" : (r && r.answer ? " · 正确答案：" + esc(r.answer) : "")) + "</span></div>"
        + '<div class="q-stem" style="padding:4px 0">' + esc(q.stem) + "</div>";
      if (q.options && q.options.length) {
        html += '<div class="fs12 dim" style="line-height:1.8">' + q.options.map((o) => {
          const letter = String(o).slice(0, 1);
          const isAns = r && r.answer && letter === r.answer;
          const isPick = r && picked && letter === picked;
          return '<div>' + esc(o) + (isAns ? ' <span class="ok-t">✓正确答案</span>' : "") + (isPick && !isAns ? ' <span class="bad-t">←你的选择</span>' : "") + "</div>";
        }).join("") + "</div>";
      }
      if (r && r.explanation) html += '<div class="fb-row" style="margin-top:6px">' + icon("bulb", 12) + " " + esc(r.explanation) + "</div>";
      if (q.hint) html += '<div class="fb-mnemonic">' + icon("bulb", 14) + " " + esc(q.hint) + "</div>";
      html += "</div>";
    });
    html += '<div class="fb-mnemonic mt14">' + icon("lock", 13) + " 已焊死不可修改，回看复习用</div></div>";
    $("exBody").innerHTML = html;
    $("exZone").scrollIntoView({ behavior: "smooth", block: "nearest" });
  }
  async function loadExercises(tutId) {
    try {
      const d = await apiGet("/api/grammar/tutorials/" + tutId + "/exercises");
      if (!d.exercises || !d.exercises.length) { $("exZone").innerHTML = ""; return; }
      // 做题痕迹：已完成的教程永久锁定，直接回显答案与解析
      let rec = null;
      try { rec = await apiGet("/api/grammar/tutorials/" + tutId + "/exercises/records"); } catch (e) { rec = null; }
      if (rec && rec.done) { renderExLocked(d, rec); return; }
      ex = { list: d.exercises, qi: 0, score: 0, streak: 0, bestStreak: 0, answered: 0, done: false, link: d.link_category, records: [] };
      renderExIntro();
    } catch (e) {
      $("exZone").innerHTML = '<div class="fb-panel bad">' + esc("随堂练习加载失败：" + e.message) + "</div>";
    }
  }
  function renderExIntro() {
    const best = exBest(currentTutId);
    $("exBody").innerHTML = '<div class="card card-pad tut-ex-intro">'
      + '<div class="flex"><span class="q-ic tone-gold">' + icon("zap", 19) + "</span>"
      + '<div class="grow"><div class="q-t">检验一下，这节真的会了吗？</div>'
      + '<div class="q-s">' + ex.list.length + " 道小题 · 约 " + Math.max(1, Math.round(ex.list.length * 0.4)) + " 分钟 · 即时判对错，答错看解析</div></div></div>"
      + (best ? '<div class="fs12 dim mt8">上次最佳：' + best.best + "/" + best.total + " 题</div>" : "")
      + '<div class="btn-row mt14"><button class="btn btn-primary btn-block" id="exStart">' + icon("play", 15) + "开始练习</button></div>"
      + "</div>";
    $("exStart").onclick = () => { sfx.play("tap"); renderExQ(); };
  }
  function renderExQ() {
    const q = ex.list[ex.qi];
    let html = '<div class="card card-pad">'
      + '<div class="flex-between mb12"><span class="pill blue">第 ' + (ex.qi + 1) + " / " + ex.list.length + " 题</span>"
      + '<span class="streak-flame' + (ex.streak > 0 ? " lit" : "") + '">' + icon("flame", 15) + " 连胜 " + ex.streak + "</span></div>"
      + '<div class="q-stem" style="padding:0 0 4px;font-size:16.5px">' + esc(q.stem) + "</div>";
    if (q.type === "choice") {
      html += '<div class="opt-list" id="exOpts">'
        + q.options.map((o) => '<button class="opt" data-k="' + esc(o[0]) + '"><span class="o-key">' + esc(o[0]) + '</span><span>' + esc(o.slice(2)) + "</span></button>").join("")
        + "</div>";
    } else {
      html += '<div class="flex mt12" style="gap:10px">'
        + '<input id="exFill" class="ex-input" placeholder="输入答案，如 were" autocomplete="off" spellcheck="false" style="flex:1">'
        + '<button class="btn btn-primary" id="exSubmit">' + icon("check", 15) + "提交</button></div>";
    }
    html += '<div id="exFb"></div></div>';
    $("exBody").innerHTML = html;
    if (q.type === "choice") {
      document.querySelectorAll("#exOpts .opt").forEach((b) => { b.onclick = () => answerEx(q, b.dataset.k); });
    } else {
      $("exSubmit").onclick = () => answerEx(q, null);
      $("exFill").addEventListener("keydown", (e) => { if (e.key === "Enter") answerEx(q, null); });
      $("exFill").focus();
    }
    $("exZone").scrollIntoView({ behavior: "smooth", block: "nearest" });
  }
  function normFill(s) { return String(s || "").trim().toLowerCase().replace(/[.!?。！？\s]+$/, ""); }
  function answerEx(q, picked) {
    let correct = false;
    if (q.type === "choice") {
      correct = picked === q.answer;
    } else {
      const inp = $("exFill");
      const val = normFill(inp ? inp.value : "");
      const ok = [q.answer].concat(q.accept || []).map(normFill);
      correct = ok.indexOf(val) >= 0;
      picked = val || "(未填写)";
    }
    if (q.type === "choice") {
      document.querySelectorAll("#exOpts .opt").forEach((b) => {
        b.disabled = true;
        if (b.dataset.k === q.answer) b.classList.add("correct");
        else if (b.dataset.k === picked) b.classList.add("wrong");
      });
    } else {
      const inp = $("exFill"); if (inp) inp.disabled = true;
      const sb = $("exSubmit"); if (sb) sb.disabled = true;
    }
    // 记录做题痕迹（永久保存）
    ex.records.push({ q_idx: ex.qi, picked: picked, correct: correct, answer: q.answer || "", explanation: q.explanation || "" });
    ex.answered++; ex.streak = correct ? ex.streak + 1 : 0;
    if (correct) ex.score++; ex.bestStreak = Math.max(ex.bestStreak, ex.streak);
    sfx.play(correct ? "correct" : "wrong");
    if (correct && ex.streak >= 3) toast("连胜 " + ex.streak + "！状态火热", "gold", 1600);
    let fb = '<div class="fb-panel ' + (correct ? "good" : "bad") + '">'
      + '<div class="flex" style="font-weight:700">' + icon(correct ? "check" : "x", 16)
      + (correct ? "答对了！" : "正确答案：" + esc(q.answer)) + "</div>"
      + (q.type === "fill" && !correct ? '<div class="fb-row dim">你填的是：' + esc(picked) + "</div>" : "")
      + '<div class="fb-row">' + esc(q.explanation) + "</div>"
      + (q.hint ? '<div class="fb-mnemonic">' + icon("bulb", 14) + " " + esc(q.hint) + "</div>" : "")
      + "</div>"
      + '<div class="btn-row mt14">'
      + (ex.answered >= ex.list.length
        ? '<button class="btn btn-primary btn-block" id="exDoneBtn">' + icon("award", 16) + "查看结果</button>"
        : '<button class="btn btn-primary btn-block" id="exNextBtn">下一题 ' + icon("arrowR", 15) + "</button>")
      + "</div>";
    $("exFb").innerHTML = fb;
    $("exFb").scrollIntoView({ behavior: "smooth", block: "nearest" });
    const nb = $("exNextBtn"), db = $("exDoneBtn");
    if (nb) nb.onclick = () => { ex.qi++; sfx.play("tap"); renderExQ(); };
    if (db) db.onclick = () => { ex.done = true; renderExResult(); };
  }
  function renderExResult() {
    saveExBest(currentTutId, ex.score, ex.list.length);
    // 永久保存做题记录（焊死：后端拒绝重复保存）
    try {
      apiPost("/api/grammar/tutorials/" + currentTutId + "/exercises/records",
        { records: ex.records, score: ex.score, total: ex.list.length, best_streak: ex.bestStreak });
    } catch (e) {}
    const pct = Math.round(ex.score / ex.list.length * 100);
    const msg = pct === 100 ? "满分！这节彻底拿下"
      : pct >= 80 ? "稳了，错题回看一遍更牢"
      : pct >= 60 ? "及格线以上，把错题弄懂就通关"
      : "别灰心，回看教程再战一轮";
    $("exBody").innerHTML = '<div class="card celebrate">'
      + '<div class="cel-badge">' + icon("trophy", 38) + "</div>"
      + '<h2 style="font-size:21px">' + esc(msg) + "</h2>"
      + '<div class="fs13 dim mt6">答对 ' + ex.score + " / " + ex.list.length + " 题 · 最高连胜 " + ex.bestStreak + "</div>"
      + '<div class="mt20">' + ringSVG(pct, 120, "正确率") + "</div>"
      + '<div class="btn-row mt20" style="justify-content:center">'
      + '<button class="btn btn-ghost" id="exTrace">' + icon("eye", 15) + "查看做题痕迹（已锁定）</button>"
      + (ex.link ? '<a class="btn btn-primary" href="/practice?tab=grammar&cat=' + encodeURIComponent(ex.link) + '">' + icon("target", 15) + "去练「" + esc(ex.link) + "」考点</a>" : "")
      + "</div>"
      + '<div class="fb-mnemonic mt14">' + icon("bulb", 14) + ' 少量多频：今天先到这，明天再来一篇，效果最好（British Council 理念）</div>'
      + "</div>";
    sfx.play("complete");
    $("exTrace").onclick = () => {
      sfx.play("tap");
      renderExLocked({ exercises: ex.list, link_category: ex.link },
        { done: true, score: ex.score, total: ex.list.length, best_streak: ex.bestStreak, records: ex.records });
    };
  }


  /* ---------- ?????British Council Grammar Reference ?? ---------- */
  let refTopic = "", refKw = "", pendingOpenId = 0;
  function renderRef() {
    $("bandZone").innerHTML = "";
    app.innerHTML = '<div class="flex-between flex-wrap mb14"><button class="btn btn-ghost" id="refBack">' + icon("chevL", 15) + "返回教程</button></div>"
      + '<div class="page-head"><h1>语法速查</h1>'
      + '<div class="sub">一屏一规则 · 每条配 2-3 句迷你例句 · 常见错误对照。查得越快，记得越牢</div></div>'
      + '<div id="refDaily" class="mb14"></div>'
      + '<input id="refSearch" class="input" placeholder="搜索：如 情态动词 / must / 条件句…" autocomplete="off">'
      + '<div id="refTopicZone" class="mt14"></div>'
      + '<div id="refList" class="mt14">' + skeletonCards(3, 70) + "</div>";
    $("refBack").onclick = () => { refMode = false; refTopic = ""; renderList(); };
    apiGet("/api/grammar/reference").then((d) => {
      let chips = '<button class="chip' + (refTopic ? "" : " active") + '" data-c="">全部 · ' + d.items.length + "</button>";
      d.topics.forEach((c) => { chips += '<button class="chip' + (refTopic === c ? " active" : "") + '" data-c="' + esc(c) + '">' + esc(c) + "</button>"; });
      $("refTopicZone").innerHTML = '<div class="chips">' + chips + "</div>";
      document.querySelectorAll("#refTopicZone .chip").forEach((c) => {
        c.onclick = () => { refTopic = c.dataset.c || ""; sfx.play("tap"); renderRefList(); };
      });
      $("refSearch").addEventListener("input", () => { refKw = $("refSearch").value.trim().toLowerCase(); renderRefList(); });
      apiGet("/api/grammar/reference/daily").then((dd) => {
        if (dd && dd.item) {
          const it = dd.item;
          $("refDaily").innerHTML = '<div class="card card-pad daily-tip">'
            + '<div class="flex-between"><span class="pill gold">今日语法一点</span>'
            + '<span class="fs12 dim">' + esc(dd.date) + " · " + esc(it.topic) + "</span></div>"
            + '<div class="ref-daily__title">' + esc(it.title) + "</div>"
            + '<div class="ref-daily__rule">' + esc(it.rule) + "</div>"
            + '<div class="fs13 mt8">' + (it.examples && it.examples[0] ? esc(it.examples[0].en) : "") + "</div>"
            + '<div class="fs12 dim">' + (it.examples && it.examples[0] ? esc(it.examples[0].cn) : "") + "</div>"
            + '<div class="btn-row mt10"><button class="btn btn-ghost" id="refOpen">' + icon("book", 13) + "打开这条速查</button></div></div>";
          $("refOpen").onclick = () => { pendingOpenId = it.id; refTopic = it.topic; refKw = ""; sfx.play("tap"); renderRefList(); };
        }
      }).catch(() => {});
      renderRefList();
    }).catch((e) => { $("refList").innerHTML = emptyState("alert", "加载失败", e.message); });
  }
  function renderRefList() {
    apiGet("/api/grammar/reference").then((d) => {
      document.querySelectorAll("#refTopicZone .chip").forEach((c) => c.classList.toggle("active", c.dataset.c === refTopic));
      const kw = refKw;
      const list = d.items.filter((it) => {
        if (refTopic && it.topic !== refTopic) return false;
        if (kw) {
          const hay = (it.title + " " + it.rule + " " + it.formula + " " + it.topic + " " + (it.mistake ? it.mistake.wrong + " " + it.mistake.right : "")).toLowerCase();
          if (hay.indexOf(kw) < 0) return false;
        }
        return true;
      });
      if (!list.length) { $("refList").innerHTML = emptyState("search", "没有匹配", "换个关键词试试，或清空搜索"); return; }
      $("refList").innerHTML = '<div class="grid stagger ref-grid">'
        + list.map((it) => refCard(it)).join("") + "</div>";
      document.querySelectorAll("#refList .ref-card").forEach((card) => {
        card.querySelector(".ref-head").onclick = () => {
          const it = d.items.find((x) => x.id === parseInt(card.dataset.id, 10));
          if (it) toggleRef(card, it);
        };
      });
      if (pendingOpenId) {
        const card = document.querySelector('#refList .ref-card[data-id="' + pendingOpenId + '"]');
        if (card) {
          const it = d.items.find((x) => x.id === pendingOpenId);
          if (it) toggleRef(card, it);
          card.scrollIntoView({ behavior: "smooth", block: "center" });
        }
        pendingOpenId = 0;
      }
    }).catch((e) => { $("refList").innerHTML = emptyState("alert", "加载失败", e.message); });
  }
  function refCard(it) {
    return '<div class="card ref-card" data-id="' + it.id + '">'
      + '<button type="button" class="ref-head" aria-expanded="false">'
      + '<span class="ref-head__top"><span class="pill blue">' + esc(it.topic) + "</span>"
      + '<span class="fs12 dim">#' + it.id + "</span></span>"
      + '<span class="ref-card__title">' + esc(it.title) + "</span>"
      + '<span class="ref-card__rule">' + esc(it.rule) + "</span>"
      + '<span class="ref-formula">' + esc(it.formula) + "</span>"
      + '<span class="ref-toggle">' + icon("chevR", 13) + " 展开例句与易错点</span></button>"
      + '<div class="ref-body hidden-row"></div></div>';
  }
  function toggleRef(card, it) {
    const body = card.querySelector(".ref-body");
    const head = card.querySelector(".ref-head");
    const isOpen = card.classList.contains("open");
    document.querySelectorAll("#refList .ref-card").forEach((c) => {
      c.classList.remove("open");
      const h = c.querySelector(".ref-head"); if (h) h.setAttribute("aria-expanded", "false");
    });
    if (isOpen) { sfx.play("tap"); return; }
    if (head) head.setAttribute("aria-expanded", "true");
    if (!body.dataset.loaded) {
      let h = "";
      (it.examples || []).forEach((e) => {
        h += '<div class="ref-ex"><div class="grow"><div class="te-en">' + esc(e.en) + "</div>"
          + '<div class="te-cn">' + esc(e.cn) + "</div></div>"
          + '<button class="icon-btn listen-ex" data-t="' + esc(e.en) + '" title="听例句">' + icon("volume", 14) + "</button></div>";
      });
      const m = it.mistake || {};
      if (m.wrong) {
        h += '<div class="tut-mistake"><div class="tm-t">常见错误</div>'
          + '<div class="tm-wrong">' + icon("x", 13) + " " + esc(m.wrong) + "</div>"
          + '<div class="tm-right">' + icon("check", 13) + " " + esc(m.right) + "</div>"
          + '<div class="tm-why">' + esc(m.why) + "</div></div>";
      }
      body.innerHTML = h;
      body.dataset.loaded = "1";
      body.querySelectorAll(".listen-ex").forEach((b) => { b.onclick = () => { speak(b.dataset.t); sfx.play("tap"); }; });
    }
    card.classList.add("open");
    sfx.play("tap");
  }

  /* ================= 带教模式 · 一屏一口全屏流（阶段一：体验层） ================= */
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

  renderList();
})();

/* ---------- 造句引导交互(2026-09): 词块重组/挖词填空/AI 自由造句 ---------- */
function bindSentenceCards() {
  document.querySelectorAll("#lessonBody .tut-sentence").forEach((box) => {
    const fb = box.querySelector(".sb-fb");
    const fbShow = (html, cls) => { if (fb) { fb.innerHTML = '<div class="fb-panel ' + (cls || "") + '">' + html + "</div>"; } };
    const say = (t) => { try { if (t) speak(t); } catch (e) {} };
    if (box.classList.contains("sb-build")) {
      const bank = box.querySelector(".sb-wbank");
      const ansBox = box.querySelector(".sb-ans");
      const ansTxt = (box.dataset.ans || "").toLowerCase().replace(/[^a-z' ]/g, " ").replace(/\s+/g, " ").trim();
      const toks = Array.prototype.map.call(bank.querySelectorAll(".sb-w"), (b) => b.textContent);
      const picked = [];
      const paint = () => {
        ansBox.innerHTML = picked.map((i) => '<span class="sb-word">' + esc(toks[i]) + "</span>").join(" ");
        bank.querySelectorAll(".sb-w").forEach((b) => b.classList.toggle("used", picked.indexOf(parseInt(b.dataset.i, 10)) >= 0));
      };
      bank.querySelectorAll(".sb-w").forEach((b) => {
        b.onclick = () => {
          const i = parseInt(b.dataset.i, 10);
          const at = picked.indexOf(i);
          if (at >= 0) { picked.splice(at, 1); } else { picked.push(i); }
          paint(); fb.innerHTML = "";
        };
      });
      box.querySelector(".sb-clear").onclick = () => { picked.length = 0; paint(); fb.innerHTML = ""; };
      box.querySelector(".sb-check").onclick = () => {
        const mine = picked.map((i) => toks[i]).join(" ").toLowerCase().replace(/[^a-z' ]/g, " ").replace(/\s+/g, " ").trim();
        if (!picked.length) { fbShow('<span class="dim">先点下面的词，把句子拼出来</span>'); return; }
        if (mine === ansTxt) {
          fbShow(icon("check", 15) + ' <b>拼对了！</b>', "good");
          say(box.dataset.ans);
        } else {
          fbShow(icon("x", 15) + " 还不对，再试试（词序/单词都能换）", "bad");
          box.querySelector(".sb-reveal").classList.remove("hidden");
          sfx && sfx.play && sfx.play("wrong");
        }
      };
      box.querySelector(".sb-reveal").onclick = () => {
        fbShow("参考原句：<b>" + esc(box.dataset.ans) + "</b>", "");
        box.querySelector(".sb-reveal").classList.add("hidden");
      };
    } else if (box.classList.contains("sb-fill")) {
      const ans = (box.dataset.ans || "").toLowerCase();
      let tries = 0;
      box.querySelectorAll(".sb-opt").forEach((b) => {
        b.onclick = () => {
          if (b.disabled) return;
          tries++;
          if (b.dataset.o.toLowerCase() === ans) {
            box.querySelectorAll(".sb-opt").forEach((x) => { x.disabled = true; x.classList.add("ok"); });
            fbShow(icon("check", 15) + " 对了！整句：<b>" + esc(box.dataset.full) + "</b>", "good");
            sfx && sfx.play && sfx.play("correct");
            say(box.dataset.full);
          } else {
            b.disabled = true; b.classList.add("bad");
            if (tries >= 3) {
              fbShow("正确答案：<b>" + esc(box.dataset.ans) + "</b> · 整句：" + esc(box.dataset.full), "bad");
            } else {
              fbShow(icon("x", 15) + " 不是这个词，再选一次", "bad");
              sfx && sfx.play && sfx.play("wrong");
            }
          }
        };
      });
    } else if (box.classList.contains("sb-write")) {
      const inp = box.querySelector(".sb-write-inp");
      const judge = box.querySelector(".sb-judge");
      const refBtn = box.querySelector(".sb-ref");
      refBtn.onclick = () => {
        fbShow("参考句：<b>" + esc(box.dataset.ref) + "</b>", "");
        say(box.dataset.ref);
      };
      judge.onclick = async () => {
        const en = (inp.value || "").trim();
        if (!en) { fbShow('<span class="dim">先写一句英文再批改</span>'); return; }
        judge.disabled = true; judge.innerHTML = icon("sparkles", 13) + " 批改中…";
        try {
          const r = await apiPost("/api/ai/sentence/judge", {
            cn: box.dataset.cn || "", en: en,
            reference: box.dataset.ref || "", topic: box.dataset.topic || "",
          });
          if (r && r.correct === true) {
            fbShow(icon("check", 15) + " <b>句子没错，写法自然！</b>" + (r.feedback ? '<div class="fb-row dim">' + esc(r.feedback) + "</div>" : ""), "good");
            sfx && sfx.play && sfx.play("correct");
          } else if (r && r.correct === false) {
            fbShow(icon("x", 15) + " <b>再打磨一下</b>" + (r.feedback ? '<div class="fb-row dim">' + esc(r.feedback) + "</div>" : ""), "bad");
            sfx && sfx.play && sfx.play("wrong");
          } else {
            fbShow(icon("eye", 15) + " AI 不可用——对照参考句自己核对：<b>" + esc(box.dataset.ref) + "</b>", "");
          }
          if (r && r.better) fbShow(fb.innerHTML + '<div class="fb-row">更地道的说法：<b>' + esc(r.better) + "</b></div>", r.correct === true ? "good" : "bad");
          if (!box.dataset.ref) refBtn.classList.remove("hidden");
        } catch (e) {
          fbShow('<span class="bad-t">' + esc((e && e.message) || "批改失败，稍后再试") + "</span>");
        }
        judge.disabled = false; judge.innerHTML = icon("sparkles", 13) + " AI 批改";
      };
    }
  });
}

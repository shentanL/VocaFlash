/* 2026-09 兜底: 旧版 app.js 无 coloredWords(缓存)时回退纯文本, 防例句/文章渲染崩 */
if (typeof window.coloredWords !== "function") { window.coloredWords = function (en) { try { return esc(en); } catch (e) { return String(en == null ? "" : en); } }; }
﻿/* 词库浏览 — 单词 / 熟词僻义 / 固定搭配 三个标签页（分层筛选·搜索·TTS·详情） */
(function () {
  const app = $("app");
  const qs = new URLSearchParams(location.search);
  let deck = store.get("deck", "zhuanshengben");
  let tab = qs.get("tab") || store.get("vocabTab") || "words";
  if (!["words", "polysemy", "phrases", "irregular"].includes(tab)) tab = "words";
  let words = [], offset = 0, totalCount = 0, searching = "", tier = "all", phraseCat = "all", PAGE = 24, searchReq = 0;
  const PHRASE_CATS = [["all", "全部"], ["动词短语", "动词短语"], ["介词短语", "介词短语"], ["形容词/副词短语", "形容词/副词短语"], ["固定句式", "固定句式"], ["数量短语", "数量短语"]];
  const PHRASE_TIPS = {
    "动词短语": "🧩 动词短语：动词 + 介词/副词/宾语构成的整体搭配，也包括动词后接 to do / doing 的固定用法（如 account for、look forward to doing、make sb do）。",
    "介词短语": "📍 介词短语：介词 + 名词/动名词构成的固定搭配，包括简单介词短语和复合介词（如 in advance、because of、according to）。",
    "形容词/副词短语": "🎯 形容词/副词短语：be + 形容词 + 介词，以及副词性固定搭配（如 be good at、be interested in、all over、at once）。",
    "固定句式": "🧱 固定句式：整句套用的高频句型与关联搭配（如 It takes sb some time to do sth、not only...but also...、as soon as...）。",
    "数量短语": "🔢 数量短语：表示数量、容器、单位的固定说法（如 a bag of、a piece of、a large number of）。"
  };


  const PIN_DECK_NAME = { zhuanshengben: "专升本", cet4: "四级", zhongkao: "中考" };

  function refreshPinChip() {
    apiGet("/api/learning/pins").then((d) => {
      const box = $("deckChips");
      if (!box) return;
      const old = document.getElementById("pinChip");
      if (old) old.remove();
      const pins = (d && d.pins) || [];
      if (!pins.length) return;
      const b = document.createElement("button");
      b.type = "button";
      b.className = "chip";
      b.id = "pinChip";
      b.innerHTML = icon("flag", 12) + " 待学队列 " + pins.length;
      b.onclick = () => showPinsModal(pins);
      box.appendChild(b);
    }).catch(() => {});
  }

  function showPinsModal(pins) {
    const mask = document.createElement("div");
    mask.className = "modal-mask";
    const rows = pins.map((p) => '<div class="flex-between" style="gap:8px;padding:10px 0;border-bottom:1px solid var(--border)">'
      + '<div><b>' + esc(p.word) + '</b><div class="fs12 dim">'
      + esc(PIN_DECK_NAME[p.deck_key] || p.deck_key || "") + " · "
      + (p.state === "pending" ? "待学" : "到期复习") + "</div></div>"
      + '<button class="btn btn-ghost" data-pin="' + p.pin_id + '" type="button">' + icon("trash", 12) + " 移出</button></div>").join("");
    mask.innerHTML = '<div class="modal"><div class="flex-between"><div class="card-title">'
      + icon("flag", 15) + " 待学队列（" + pins.length + '）</div><button class="icon-btn" id="pinClose">' + icon("x", 17) + "</button></div>"
      + '<div class="fs12 dim" style="margin:6px 0 8px">搜索点击的单词会优先进入下一轮标准学习。</div>'
      + rows + "</div>";
    document.body.appendChild(mask);
    mask.onclick = (e) => { if (e.target === mask) mask.remove(); };
    mask.querySelector("#pinClose").onclick = () => mask.remove();
    mask.querySelectorAll("[data-pin]").forEach((b) => {
      b.onclick = async () => {
        const id = parseInt(b.dataset.pin, 10);
        if (!id) return;
        b.disabled = true;
        try {
          await apiDel("/api/learning/pins/" + id);
          mask.remove(); refreshPinChip(); toast("已移出待学队列", "", 1600);
        } catch (e) { b.disabled = false; toast(e.message || "移出失败", "err"); }
      };
    });
  }

  const pinLast = {};
  const pinBusy = {};
  async function rememberWord(w) {
    if (!w || !w.word || !w.id) return;
    const key = String(w.word).toLowerCase();
    const now = Date.now();
    if (pinBusy[key] || (pinLast[key] && now - pinLast[key] < 600)) return;
    pinLast[key] = now; pinBusy[key] = true;
    try {
      const r = await apiPost("/api/learning/pins", { word_id: w.id, word: w.word, source: "search" });
      if (r && r.status === "created") {
        toast("已加入标准学习队列", "ok", 5000, { label: "撤销", onClick: () => undoPin(r) });
        refreshPinChip();
      } else if (r && r.status === "exists") {
        toast("已在标准学习队列", "", 1800);
        refreshPinChip();
      } else if (r && r.status === "rejected") {
        toast(r.reason || "无法加入学习队列", "err", 2600);
      }
    } catch (e) { toast(e.message || "加入失败", "err", 2600); }
    finally { setTimeout(() => { delete pinBusy[key]; }, 600); }
  }

  async function undoPin(r) {
    if (!r || !r.pin_id) return;
    try {
      await apiDel("/api/learning/pins/" + r.pin_id);
      refreshPinChip();
      toast("已撤销加入", "", 1500);
    } catch (e) { toast(e.message || "撤销失败", "err"); }
  }

  function tabBtn(key, label, ic, badge) {
    return '<button class="tab-btn' + (tab === key ? " active" : "") + '" data-t="' + key + '">'
      + icon(ic, 15) + esc(label) + (badge ? '<span class="tab-badge">' + badge + "</span>" : "") + "</button>";
  }

  function renderShell() {
    app.innerHTML = '<div class="flex-between flex-wrap mb14"><a class="btn btn-ghost" href="/study">' + icon("chevL", 15) + "返回背单词</a></div>"
      + '<div class="page-head"><h1>词库</h1>'
      + '<div class="sub">浙江专升本考纲重点：一词多义 · 熟词僻义 · 短语搭配</div></div>'
      + '<div class="tabs mb14" id="tabs">'
      + tabBtn("words", "单词", "library")
      + tabBtn("polysemy", "熟词僻义", "eye")
      + tabBtn("phrases", "固定搭配", "link")
      + tabBtn("irregular", "必背变形", "refresh")
      + "</div>"
      + '<div class="flex flex-wrap mb14" style="gap:10px" id="topBar"></div>'
      + '<div id="wordZone">' + skeletonCards(6, 92) + "</div>"
      + '<div class="tac mt20" id="moreZone"></div>';

    document.querySelectorAll("#tabs .tab-btn").forEach((b) => {
      b.onclick = () => { tab = b.dataset.t; searching = ""; searchReq++; store.set("vocabTab", tab); renderShell(); sfx.play("tap"); };
    });
    if (tab === "words") renderWordBar(); else renderFeatureBar();
    load(true);
  }

  function renderWordBar() {
    const bar = $("topBar");
    bar.innerHTML = '<div class="chips" id="deckChips"></div>'
      + '<div class="grow"></div>'
      + '<div style="position:relative;min-width:220px;flex:1;max-width:320px">'
      + '<input class="input" id="searchInput" placeholder="搜索全部词库 · 单词/释义/音标…" style="padding-left:36px">'
      + '<span style="position:absolute;left:11px;top:10px;color:var(--faint)">' + icon("search", 16) + "</span></div>";
    apiGet("/api/decks").then((d) => {
      if (deck !== "collected" && !d.decks.some((x) => x.key === deck)) deck = d.decks[0].key;
      let chips = '<button class="chip' + (deck === "collected" ? " active" : "") + '" data-k="collected">'
        + icon("flag", 12) + " 生词本</button>";
      d.decks.forEach((x) => {
        chips += '<button class="chip' + (x.key === deck ? " active" : "") + '" data-k="' + x.key + '">'
          + esc(x.name) + " · 核心</button>";
      });
      $("deckChips").innerHTML = chips;
      document.querySelectorAll("#deckChips .chip").forEach((c) => {
        c.onclick = () => { deck = c.dataset.k; store.set("deck", deck);
          document.querySelectorAll("#deckChips .chip").forEach((y) => y.classList.toggle("active", y === c));          sfx.play("tap"); load(true); };
      });
      refreshPinChip();
      apiGet("/api/words/collected?limit=1").then((c) => {
        const el = document.querySelector('#deckChips [data-k="collected"]');
        if (el) el.textContent = "生词本 " + (c.total || 0);
      }).catch(() => {});
    }).catch(() => { $("deckChips").innerHTML = '<span class="dim fs13">后端未连接</span>'; });
    // 2026-09 CEO 拍板: 基础/核心/提高三层全解锁, tier 保持 all(词卡自带分层徽章)
    bindSearch();
  }

  function renderFeatureBar() {
    $("topBar").innerHTML =
      '<div style="position:relative;min-width:220px;flex:1;max-width:320px">'
      + '<input class="input" id="searchInput" placeholder="' + (tab === "polysemy" ? "搜索单词/释义…" : "搜索词组/释义…") + '" style="padding-left:36px">'
      + '<span style="position:absolute;left:11px;top:10px;color:var(--faint)">' + icon("search", 16) + "</span></div>"
      + (tab === "phrases" ? '<div class="chips" id="catChips" style="flex:1;min-width:0"></div>' : "")
      + '<div class="grow"></div>'
      + '<span class="dim fs12">共 <b id="featTotal">0</b> 条</span>';
    if (tab === "phrases") {
      $("catChips").innerHTML = PHRASE_CATS.map(([k, l]) =>
        '<button class="chip mini' + (phraseCat === k ? " active" : "") + '" data-c="' + k + '">' + l + "</button>").join("");
      document.querySelectorAll("#catChips .chip").forEach((c) => {
        c.onclick = () => { phraseCat = c.dataset.c;
          document.querySelectorAll("#catChips .chip").forEach((y) => y.classList.toggle("active", y === c));
          sfx.play("tap"); load(true); };
      });
    }
    bindSearch();
  }

  function bindSearch() {
    let deb;
    $("searchInput").oninput = (e) => {
      clearTimeout(deb);
      deb = setTimeout(() => { searching = e.target.value.trim(); load(true); }, 350);
    };
  }

  async function load(reset) {
    if (reset) { offset = 0; words = []; $("wordZone").innerHTML = skeletonCards(6, 92); }
    const reqId = ++searchReq;
    try {
      let d;
      if (tab === "words") {
        if (deck === "collected") {
          d = await apiGet("/api/words/collected?limit=" + PAGE + "&offset=" + offset
            + (searching ? "&q=" + encodeURIComponent(searching) : ""));
        } else {
          const base = "/api/words/" + deck;
          d = searching
            ? await apiGet(base + "/search?q=" + encodeURIComponent(searching)
                + "&limit=" + PAGE + "&offset=" + offset)
            : await apiGet(base + "?limit=" + PAGE + "&offset=" + offset + "&tier=" + tier + "&sort=tier");
        }
      } else {
        const kind = tab === "polysemy" ? "polysemy" : tab === "phrases" ? "phrases" : "irregular";
        const ep = "/api/zsb/" + kind;
        const catQ = (kind === "phrases" && phraseCat && phraseCat !== "all") ? "&cat=" + encodeURIComponent(phraseCat) : "";
        d = await apiGet(ep + "?limit=" + PAGE + "&offset=" + offset + catQ + (searching ? "&q=" + encodeURIComponent(searching) : ""));
        d.words = d.items || [];
      }
      if (reqId !== searchReq) return;              // B5：旧请求晚到不能覆盖新结果
      const list = d.words || [];
      totalCount = searching ? (d.total != null ? d.total : d.count) : d.total;
      words = reset ? list : words.concat(list);
      offset = words.length;
      if (tab !== "words" && $("featTotal")) $("featTotal").textContent = d.total;
      render();
    } catch (e) {
      if (reqId !== searchReq) return;
      // 保留已有列表时只提示重试；没有列表则给出重试按钮，避免整页只剩“加载失败”
      if (words.length) {
        $("moreZone").innerHTML = '<button class="btn btn-ghost" id="vocabRetry">' + icon("refresh", 14) + " 加载失败，点击重试</button>";
        const rb = document.getElementById("vocabRetry");
        if (rb) rb.onclick = () => load(false);
        if (window.toast) toast("加载失败，请重试", "err");
      } else {
        $("wordZone").innerHTML = emptyState("alert", "加载失败", e.message)
          + '<div class="tac mt14"><button class="btn btn-primary" id="vocabRetry2">' + icon("refresh", 14) + " 重新加载</button></div>";
        const rb = document.getElementById("vocabRetry2");
        if (rb) rb.onclick = () => load(true);
      }
    }
  }

  function render() {
    if (!words.length) {
      $("wordZone").innerHTML = emptyState("search", "没找到", searching ? "换个关键词试试" : "");
      $("moreZone").innerHTML = "";
      return;
    }
    if (tab === "irregular") {
      // 必背变形：按 高频不规则复数 / 高频不规则动词 / 不规则比较级最高级 分组
      const groups = {};
      words.forEach((w) => { (groups[w.group] = groups[w.group] || []).push(w); });
      let gh = '<div style="font-size:13px;color:var(--dim,#7a8699);background:rgba(79,140,255,.08);border:1px dashed rgba(79,140,255,.35);border-radius:12px;padding:10px 14px;margin:6px 0 14px;line-height:1.7">✅ 每张卡都有依据：卡片上的 “真题 × N” = 该词形在浙江历年真题中出现的总次数，数字越大越优先背；标 “教材级” 的真题暂未出现，但在浙江考纲词库内，照样要背。选词填空(15选10)考的就是这些变形。</div>';
      Object.keys(groups).forEach((g) => {
        gh += '<div class="fs13 mono dim" style="margin:16px 0 8px">' + esc(g) + " · " + groups[g].length + " 条</div>"
          + '<div class="word-grid stagger">' + groups[g].map((w) => irregularCard(w)).join("") + "</div>";
      });
      $("wordZone").innerHTML = gh;
    } else {
      let html = (tab === "phrases" && phraseCat !== "all" && PHRASE_TIPS[phraseCat])
        ? '<div style="font-size:13px;color:var(--dim,#7a8699);background:rgba(79,140,255,.08);border:1px dashed rgba(79,140,255,.35);border-radius:12px;padding:10px 14px;margin:6px 0 14px;line-height:1.7">' + PHRASE_TIPS[phraseCat] + '</div>'
        : "";
      html += '<div class="word-grid stagger">';
      words.forEach((w, i) => {
        if (tab === "polysemy") html += polyCard(w, i);
        else if (tab === "phrases") html += phraseCard(w, i);
        else html += wordCard(w, i);
      });
      $("wordZone").innerHTML = html + "</div>";
    }
    $("moreZone").innerHTML = (offset < totalCount)
      ? '<button class="btn btn-ghost" id="moreBtn">'
        + (searching ? "加载更多（已看 " + offset + " / " + totalCount + " 条）"
                     : "加载更多（已看 " + offset + " / " + totalCount + " 词 · 全量词库）")
        + "</button>"
      : '<span class="faint fs12">' + (searching ? "共匹配 " + totalCount + " 条（全量词库）" : "共 " + totalCount + " 词（全量词库；背单词只从核心池取词）") + "</span>";
    if ($("moreBtn")) $("moreBtn").onclick = () => load(false);
    document.querySelectorAll(".word-card[data-i]").forEach((el) => {
      const w = words[parseInt(el.dataset.i, 10)];
      el.onclick = () => { openWord(w); };
      // Decision A：仅搜索态点击「词头行」入队（不打开详情）；卡片正文仍只开详情
      const head = el.querySelector(".w-word");
      if (tab === "words" && searching.trim() && deck !== "collected" && head) {
        el.classList.add("pin-search");
        head.onclick = (e) => {
          if (e.target && e.target.closest && e.target.closest(".word-col,.word-del")) return;
          e.stopPropagation();
          const sel = window.getSelection ? String(window.getSelection() || "") : "";
          if (sel.trim()) return;                  // 划词时不误加
          if (w && w.word && w.id) rememberWord(w);
        };
      }
    });
    document.querySelectorAll(".word-card .word-del").forEach((b) => {
      b.onclick = (e) => { e.stopPropagation(); delCollected(parseInt(b.dataset.i, 10), b); };
    });
    document.querySelectorAll(".word-card .word-col").forEach((b) => {
      b.onclick = (e) => { e.stopPropagation(); collectWord(parseInt(b.dataset.i, 10), b); };
    });
    bindFeatureActions();
    const _warm = [];
    words.slice(0, 30).forEach((w) => {
      if (w.word) _warm.push(w.word);
      else if (w.phrase) _warm.push(w.phrase);
      if (w.example) _warm.push(w.example);
    });
    warmTts(_warm);
  }

  function tierBadge(t) {
    const map = { core: ["核心", "t-core"], advanced: ["提高", "t-advanced"], basic: ["基础", "t-basic"] };
    const [label, cls] = map[t] || ["", ""];
    return '<span class="tier-badge ' + cls + '">' + label + "</span>";
  }

  function wordCard(w, i) {
    return '<div class="card word-card" data-i="' + i + '" role="button" tabindex="0">'
      + '<div class="w-word">' + (w.mnemonic ? '<span class="mn-dot" title="有记忆法"></span>' : "")
      + '<span class="' + mcWordClass(w.multiclass) + '">' + esc(w.word) + '</span>' + tierBadge(w.tier_key)
      + (deck === "collected"
        ? '<button class="word-del" data-i="' + i + '" title="移出生词本" style="margin-left:auto">' + icon("trash", 13) + "</button>"
        : '<button class="word-col" data-i="' + i + '" title="加入生词本" style="margin-left:auto">' + icon("flag", 13) + "</button>")
      + "</div>"
      + '<div class="w-ph">/' + esc(mainPhonetic(w.phonetic)) + '/</div>'
      + '<div class="w-mean">' + esc(w.meaning || "") + countBadge(w.countability) + pluralBadge(w.plural) + multiclassBadge(w.multiclass) + "</div></div>";
  }

  function polyCard(w, i) {
    return '<div class="card word-card" data-i="' + i + '" role="button" tabindex="0">'
      + '<div class="w-word">' + icon("eye", 14) + '<span class="' + mcWordClass(w.multiclass) + '">' + esc(w.word) + '</span>'
      + (deck === "collected" ? "" : '<button class="word-col" data-i="' + i + '" title="加入生词本" style="margin-left:auto">' + icon("flag", 13) + "</button>") + "</div>"
      + '<div class="w-ph">常见义：<s class="dim">' + esc(w.common || "") + "</s></div>"
      + '<div class="w-mean" style="color:var(--gold,#e8a838)">考点义：' + esc(w.uncommon || "") + "</div>"
      + '<div class="w-ex">' + coloredWords(w.example || "", w.example_roles) + "</div>"
      + (w.example_cn ? '<div class="w-cn">' + esc(w.example_cn) + "</div>" : "") + "</div>";
  }

  function irregularCard(w) {
    return '<div class="card card-pad irr-card">'
      + '<div class="irr-en">' + esc(w.en)
        + (w.freq ? '<span style="margin-left:8px;font-size:11px;font-weight:700;color:#4f8cff;background:rgba(79,140,255,.12);padding:2px 9px;border-radius:999px;vertical-align:middle;white-space:nowrap" title="该词形在浙江专升本真题中出现的总次数">真题×' + w.freq + '</span>' : '<span style="margin-left:8px;font-size:11px;font-weight:700;color:#b8860b;background:rgba(232,168,56,.14);padding:2px 9px;border-radius:999px;vertical-align:middle;white-space:nowrap" title="在浙江考纲词库内，真题暂未出现，教材必背">教材级</span>')
        + "</div>"
      + '<div class="irr-zh">' + esc(w.zh) + "</div>"
      + (w.tip ? '<div class="irr-tip">' + icon("bulb", 12) + " " + esc(w.tip) + "</div>" : "")
      + (w.note ? '<div class="irr-note">' + icon("book-open", 13) + " " + esc(w.note) + "</div>" : "")
      + "</div>";
  }
  function phraseCard(w, i) {
    return '<div class="card word-card" data-i="' + i + '" role="button" tabindex="0">'
      + '<div class="w-word" style="color:var(--primary,#4f8cff)">' + icon("link", 14) + esc(w.phrase)
        + (w.freq ? '<span style="margin-left:8px;font-size:11px;font-weight:700;color:#4f8cff;background:rgba(79,140,255,.12);padding:2px 9px;border-radius:999px;vertical-align:middle;white-space:nowrap" title="该句型在浙江专升本真题中出现的总次数">真题×' + w.freq + '</span>' : '')
      + "</div>"
      + '<div class="w-mean">' + esc(w.meaning || "") + countBadge(w.countability) + pluralBadge(w.plural) + multiclassBadge(w.multiclass) + "</div>"
      + '<div class="w-ex">' + coloredWords(w.example || "", w.example_roles) + "</div>"
      + (w.example_cn ? '<div class="w-cn">' + esc(w.example_cn) + "</div>" : "")
      + (w.note ? '<div class="fs12" style="margin-top:8px;color:#b8860b;line-height:1.6">' + icon("bulb", 12) + " " + esc(w.note) + "</div>" : "")
      + "</div>";
  }

  function bindFeatureActions() {
    document.querySelectorAll(".word-card[data-i] .w-ex").forEach((el) => {
      el.addEventListener("click", (e) => { e.stopPropagation(); speak(el.textContent.trim()); });
    });
  }

  /* ---------- 加入生词本（词库任意单词卡一键收藏） ---------- */
  async function collectWord(i, btn) {
    const w = words[i];
    if (!w) return;
    const wordKey = w.word || w.phrase || "";
    if (!wordKey) return;
    btn.disabled = true;
    try {
      const r = await apiPost("/api/words/collect", { word: wordKey, source: "词库" });
      if (r && r.collected === false) {
        btn.disabled = false;
        if (r.already) toast(r.status || "已在生词本/复习中", "", 1800);
        else toast(r.reason || r.status || "加入失败", "err", 2600);
        return;
      }
      btn.innerHTML = icon("check", 13);
      btn.classList.add("on");
      toast((r && r.status) || "已加入生词本", "ok", 1800);
      refreshPinChip();
      apiGet("/api/words/collected?limit=1").then((cc) => {
        const el = document.querySelector('#deckChips [data-k="collected"]');
        if (el) el.textContent = "生词本 " + (cc.total || 0);
      }).catch(() => {});
    } catch (e) {
      btn.disabled = false;
      toast(e.message || "加入失败", "err");
    }
  }

  /* ---------- 移出生词本 ---------- */
  async function delCollected(i, btn) {
    const w = words[i];
    if (!w) return;
    const wordKey = w.word || w.phrase || "";
    try {
      await apiDel("/api/words/collected/" + encodeURIComponent(wordKey));
      words.splice(i, 1);
      totalCount = Math.max(0, totalCount - 1);
      offset = words.length;
      const card = btn.closest(".word-card");
      if (card) { card.style.transition = "opacity .2s, transform .2s"; card.style.opacity = "0"; card.style.transform = "translateY(-6px)"; }
      setTimeout(render, 200);
      apiGet("/api/words/collected?limit=1").then((cc) => {
        const el = document.querySelector('#deckChips [data-k="collected"]');
        if (el) el.textContent = "生词本 " + (cc.total || 0);
      }).catch(() => {});
      toast("已移出生词本", "");
      refreshPinChip();
      sfx.play("tap");
    } catch (e) { toast(e.message, "err"); }
  }

  /* ---------- 单词详情弹层（沿用原逻辑 + 分层徽标） ---------- */
  function openWord(w) {
    const mask = document.createElement("div");
    mask.className = "modal-mask";
    mask.innerHTML = '<div class="modal">'
      + '<div class="flex-between"><span class="pill blue">' + esc(deck === "collected" ? "生词本" : deck)
      + (w.tier ? " · " + esc(w.tier) : "") + '</span>'
      + '<button class="icon-btn" id="mClose">' + icon("x", 17) + "</button></div>"
      + '<div class="tac mt14"><div style="font-size:36px;font-weight:800;font-family:var(--mono)">' + esc(w.word || w.phrase || "") + "</div>"
      + '<div class="dim mono mt8">' + esc(mainPhonetic(w.phonetic) || (tab === "polysemy" ? (w.common || "") : "")) + "</div>"
      + '<div class="btn-row mt14" style="justify-content:center">'
      + '<button class="btn btn-ghost" id="mPlay">' + icon("volume", 15) + "发音</button>"
      + '<button class="btn btn-ghost" id="mCopy">' + icon("clipboard", 15) + "复制单词</button>"
      + "</div></div>"
      + (tab === "polysemy"
        ? '<div class="fb-panel mt14"><div class="dim">常见义：' + esc(w.common || "") + "</div>"
          + '<div class="mt8" style="font-weight:700;color:var(--gold,#e8a838)">考点义：' + esc(w.uncommon || "") + "</div></div>"
        : '<div class="fb-panel mt14"><b>' + esc((w.meaning || "")) + "</b></div>")
      + '<div id="mDetail"></div>'
      + (w.example ? '<div class="fc-block mt8"><div class="flex-between"><div class="grow">' + coloredWords(w.example, w.example_roles)
        + '</div><button class="icon-btn" id="mPlayEx" style="border-color:var(--border)">' + icon("volume", 14) + "</button></div>"
        + (w.example_cn ? '<div class="b-cn">' + esc(w.example_cn) + "</div>" : "") + "</div>" : "")
      + (w.mnemonic ? '<div class="fc-block fc-mnemonic mt8"><div class="b-t">' + icon("bulb", 13) + "记忆法</div>" + esc(w.mnemonic) + "</div>" : "")
      + '<div id="mAi"></div>'
      + '<div class="btn-row mt14">'
      + '<button class="btn btn-ghost" id="mAiBtn">' + icon("sparkles", 15) + "AI 讲解</button>"
      + '<a class="btn btn-blue" href="/pronounce?word=' + encodeURIComponent(w.word || w.phrase || "") + '">' + icon("mic", 14) + "练发音</a>"
      + (deck === "collected"
        ? '<button class="btn btn-ghost" id="mDelCol">' + icon("trash", 14) + "移出生词本</button>"
        : '<button class="btn btn-ghost" id="mAddCol">' + icon("flag", 14) + "加入生词本</button>")
      + "</div></div>";
    document.body.appendChild(mask);
    mask.onclick = (e) => { if (e.target === mask) mask.remove(); };
    mask.querySelector("#mClose").onclick = () => mask.remove();
    mask.querySelector("#mPlay").onclick = () => speak(w.word || w.phrase);
    const mCopy = mask.querySelector("#mCopy");
    if (mCopy && window.VocaMoments) {
      VocaMoments.bindCopy(mCopy, w.word || w.phrase || "", {
        copiedLabel: "已复制",
        onCopied: () => toast("已复制：" + (w.word || w.phrase || ""), "ok")
      });
    }
    // 打开详情即预拉音频，点“发音”时直接命中缓存，不再等合成
    try { preloadAudio(w.word || w.phrase || ""); } catch (e) {}
    const exBtn = mask.querySelector("#mPlayEx");
    if (exBtn) exBtn.onclick = () => speak(w.example);
    apiGet("/api/vocab/detail?word=" + encodeURIComponent(w.word || w.phrase || "")).then((dd) => {
      const z = mask.querySelector("#mDetail");
      if (!z) return;
      let h = "";
      const exs = (dd.examples || []).filter((e) => (e.en || "").trim() !== (w.example || "").trim());
      if (exs.length) {
        h += '<div class="fc-block mt8"><div class="b-t">' + icon("book", 13) + "更多真实例句 · 语境里记"
          + (exs.some((e) => e.src === "真题") ? ' <span class="pill red" style="padding:0 6px;font-size:10px">含真题</span>' : "") + '</div>'
          + exs.map((e) => '<div class="ref-ex" style="margin:8px 0"><div class="grow"><div>' + esc(e.en) + "</div>"
            + (e.cn ? '<div class="b-cn">' + esc(e.cn) + "</div>" : "")
            + (e.src === "真题" ? '<div class="fs11" style="color:var(--danger);margin-top:2px">真题例句</div>' : "")
            + '</div><button class="icon-btn vx-listen" data-t="' + esc(e.en) + '">' + icon("volume", 14) + "</button></div>").join("")
          + "</div>";
      }
      if (dd.collocations && dd.collocations.length) h += '<div class="fc-block fc-coll mt8"><div class="b-t">' + icon("layers", 13) + "常考搭配"
        + (dd.collocations.some((x) => x.src === "真题") ? ' <span class="pill red" style="padding:0 6px;font-size:9px">真题高频</span>' : "") + "</div>"
        + dd.collocations.slice(0, 8).map((x) => '<div class="coll-row' + (x.src === "真题" ? " wz" : "") + '"><span class="coll-p">' + esc(x.p) + "</span><span class=\"coll-m\">" + esc(x.m) + "</span></div>").join("") + "</div>";
      if (dd.polysemy) h += '<div class="fb-panel mt8" style="border-color:var(--gold,#e8a838)"><div class="dim">常见义：' + esc(dd.polysemy.common) + '</div><div style="font-weight:700;color:var(--gold,#e8a838);margin-top:4px">考点僻义：' + esc(dd.polysemy.uncommon) + '</div></div>';
      if (dd.affix && (dd.affix.prefix || dd.affix.suffix)) {
        h += '<div class="fc-block fc-affix mt8"><div class="b-t">' + icon("layers", 13) + "词根词缀</div><div class=\"affix-row\">"
          + (dd.affix.prefix ? '<span class="afx pre">' + esc(dd.affix.prefix) + '<i>' + esc(dd.affix.prefix_mean) + '</i></span>' : '')
          + '<span class="afx root">' + esc(dd.affix.root)
          + (dd.affix.root_mean ? '<i>' + esc(dd.affix.root_mean) + '</i>' : '') + '</span>'
          + (dd.affix.suffix ? '<span class="afx suf">' + esc(dd.affix.suffix) + '<i>' + esc(dd.affix.suffix_mean) + '</i></span>' : '')
          + '</div></div>';
      }
      if (dd.related && dd.related.length) h += '<div class="fc-block fc-related mt8"><div class="b-t">' + icon("link", 13) + "派生词 · 一起记</div><div class=\"chips afx-chips\">" + dd.related.map((rw) => '<span class="chip mini">' + esc(rw) + '</span>').join('') + '</div></div>';
      if (dd.homophone) h += '<div class="fc-block fc-homophone mt8"><div class="b-t">' + icon("zap", 13) + "谐音记 · " + esc(dd.homophone.phon || "") + "</div>"
        + esc(dd.homophone.text) + "</div>";
      if (dd.word_forms) h += '<div class="fc-block fc-forms mt8"><div class="b-t">' + icon("layers", 13) + "单词变形（词性转换）</div>"
        + '<div class="wf-grid">'
        + dd.word_forms.forms.map((x) =>
            '<span class="wf-chip wf-' + (String(x.pos || "").indexOf("v.") === 0 ? "v" : String(x.pos || "").indexOf("n.") === 0 ? "n" : String(x.pos || "").indexOf("adj.") === 0 ? "a" : String(x.pos || "").indexOf("adv.") === 0 ? "ad" : "o") + '">'
            + '<span class="wf-pos">' + esc(x.pos) + "</span><span class=\"wf-w\">" + esc(x.form) + "</span>"
            + '<span class="wf-zh">' + esc(x.zh) + "</span></span>").join("")
        + "</div></div>";
      if (dd.confusable && dd.confusable.length) h += '<div class="fc-block fc-confusable mt8"><div class="b-t">' + icon("alert", 13) + "形近词辨析（易混陷阱）</div>"
        + dd.confusable.map((g) => '<div class="cf-row"><div class="cf-words">' + g.words.map(esc).join(" vs ") + "</div>"
          + '<div class="cf-zh">' + esc(g.zh) + "</div>"
          + '<div class="cf-diff">' + esc(g.diff) + "</div>"
          + '<div class="cf-tip">' + esc(g.tip) + "</div></div>").join("")
        + "</div>";
      if (h) z.innerHTML = h;
      z.querySelectorAll(".vx-listen").forEach((b) => { b.onclick = () => { speak(b.dataset.t); sfx.play("tap"); }; });
    }).catch(() => {});
    const mDelCol = mask.querySelector("#mDelCol");
    if (mDelCol) mDelCol.onclick = async () => {
      try {
        const wk = w.word || w.phrase || "";
        await apiDel("/api/words/collected/" + encodeURIComponent(wk));
        mask.remove();
        const low = wk.toLowerCase();
        words = words.filter((x) => (x.word || x.phrase || "").toLowerCase() !== low);
        totalCount = Math.max(0, totalCount - 1);
        offset = words.length;
        render();
        apiGet("/api/words/collected?limit=1").then((cc) => {
          const el = document.querySelector('#deckChips [data-k="collected"]');
          if (el) el.textContent = "生词本 " + (cc.total || 0);
        }).catch(() => {});
        toast("已移出生词本", "");
      } catch (e) { toast(e.message, "err"); }
    };
    const mAddCol = mask.querySelector("#mAddCol");
    if (mAddCol) mAddCol.onclick = async () => {
      mAddCol.disabled = true;
      try {
        const r = await apiPost("/api/words/collect", { word: w.word || w.phrase || "", source: "词库" });
        if (r && r.collected === false) {
          mAddCol.disabled = false;
          if (r.already) toast(r.status || "已在生词本/复习中", "", 1800);
          else toast(r.reason || r.status || "加入失败", "err", 2600);
          return;
        }
        mAddCol.innerHTML = icon("check", 14) + " 已加入生词本";
        toast((r && r.status) || "已加入生词本", "ok", 1800);
        refreshPinChip();
        apiGet("/api/words/collected?limit=1").then((cc) => {
          const el = document.querySelector('#deckChips [data-k="collected"]');
          if (el) el.textContent = "生词本 " + (cc.total || 0);
        }).catch(() => {});
      } catch (e) { mAddCol.disabled = false; toast(e.message || "加入失败", "err"); }
    };
    mask.querySelector("#mAiBtn").onclick = async () => {
      const z = mask.querySelector("#mAi");
      if (!z) return;
      z.innerHTML = '<div class="fb-panel mt8">' + icon("sparkles", 15) + " AI 正在讲这个词…</div>";
      try {
        const r = await apiPost("/api/ai/explain/word", { word: w.word || w.phrase || "", phonetic: w.phonetic || "", meaning: w.meaning || w.uncommon || "" });
        const text = r.explain || r.explanation || r.text || r.answer || "";
        z.innerHTML = '<div class="fb-panel mt8" style="border-color:var(--primary-deep)">'
          + '<div class="flex" style="font-weight:700;color:var(--primary)">' + icon("sparkles", 15) + "AI 讲解</div>"
          + '<div class="mt8" style="white-space:pre-wrap">' + esc(text) + "</div></div>";
      } catch (e) { z.innerHTML = '<div class="fb-panel bad mt8">' + esc(e.message) + "</div>"; }
    };
  }

  {
    const urlTab = qs.get("tab");
    tab = urlTab ? urlTab : store.get("vocabTab", tab);
    if (!["words", "polysemy", "phrases", "irregular"].includes(tab)) tab = "words";
  }
  renderShell();
})();

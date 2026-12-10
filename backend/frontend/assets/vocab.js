/* 2026-09 兜底: 旧版 app.js 无 coloredWords(缓存)时回退纯文本, 防例句/文章渲染崩 */
if (typeof window.coloredWords !== "function") { window.coloredWords = function (en) { try { return esc(en); } catch (e) { return String(en == null ? "" : en); } }; }
/* 词库浏览 — 单词 / 熟词僻义 / 固定搭配 三个标签页（分层筛选·搜索·TTS·详情） */
(function () {
  const app = $("app");
  const qs = new URLSearchParams(location.search);
  let deck = store.get("deck", "zhuanshengben");
  let tab = qs.get("tab") || "words";
  let words = [], offset = 0, totalCount = 0, searching = "", tier = "all", phraseCat = "all", PAGE = 24;
  let wordSeq = 0;   // 详情弹层的请求序号（换了词就丢弃旧响应）
  const PHRASE_CATS = [["all", "全部"], ["动词+sb+to do", "动词+sb+to do"], ["只接 to do", "只接 to do"], ["只接 doing", "只接 doing"], ["to doing 易混", "to doing 易混"], ["使役/感官动词", "使役/感官动词"], ["固定句式", "固定句式"], ["动词短语", "动词短语"], ["介词短语", "介词短语"], ["复杂介词", "复杂介词"], ["副词短语", "副词短语"], ["be+形+介词", "be+形+介词"], ["关联短语", "关联短语"], ["数量短语", "数量短语"]];
  const PHRASE_TIPS = {
    "动词+sb+to do": "动词+某人+去做某事：tell / ask / want / allow / encourage / force / remind / persuade / teach… + sb + to do。卡片上“真题×N”=浙江真题里真实出现过，数字越大越优先背。",
    "只接 to do": "口诀：决心学会想希望，拒绝设法愿假装；主动答应选计划，同意请求帮一帮。这些动词后面只能接 to do（不能接 doing）。",
    "只接 doing": "口诀：考虑建议盼原谅，承认成功要推迟；避免错过继续练，否认完成就欣赏；禁止想象才冒险，不禁介意准逃亡。这些后面只能接 doing。",
    "to doing 易混": "这里的 to 是介词，不是不定式标志！介词后接 doing：be used to / look forward to / object to / devote oneself to / get down to…“到底接 to do 还是 to doing，看 to 是不是介词”这一句就够。",
    "使役/感官动词": "五看(see / look at / watch / notice / observe) 三使役(make / let / have) 二听(hear / listen to) 一感(feel) 半帮助(help)：主动省掉 to，被动加回 to（be made to do）。还分“做过”do 与“正在做”doing。",
    "固定句式": "高频固定句式：整块记住直接用，写作翻译都能套。注意 remember/forget/regret/try/stop/mean/go on 接 to do 与 doing 意思不同！"
  };

  function tabBtn(key, label, ic, badge) {
    const on = tab === key;
    return '<button type="button" class="tab-btn' + (on ? " active" : "") + '" id="tab-' + key + '" role="tab" data-t="' + key + '" aria-selected="' + on + '" aria-controls="wordZone" tabindex="' + (on ? "0" : "-1") + '">'
      + icon(ic, 15) + "<span>" + esc(label) + "</span>" + (badge ? '<span class="tab-badge">' + badge + "</span>" : "") + "</button>";
  }

  function skeleton(n) {
    let s = '<div class="vb-skel" role="status" aria-busy="true" aria-label="加载中">';
    for (let i = 0; i < (n || 6); i++) s += '<div class="vb-skel__card"></div>';
    return s + "</div>";
  }
  function stateHTML(kind, title, reason, action) {
    if (window.VF && VF.ui && VF.ui.state) return VF.ui.state(kind, { title: title, reason: reason, action: action });
    return emptyState(kind === "error" ? "alert" : "search", title, reason);
  }

  function renderShell() {
    app.innerHTML = '<div class="vb-back"><a class="btn" href="/study">' + icon("chevL", 15) + "返回背单词</a></div>"
      + '<header class="vb-head"><h1>词库</h1>'
      + '<p class="vb-sub">浙江专升本考纲重点：一词多义 · 熟词僻义 · 短语搭配</p></header>'
      + '<div class="vb-tabs" id="tabs" role="tablist" aria-label="词库分类">'
      + tabBtn("words", "单词", "library")
      + tabBtn("polysemy", "熟词僻义", "eye")
      + tabBtn("phrases", "固定搭配", "link")
      + tabBtn("irregular", "必背变形", "refresh")
      + "</div>"
      + '<div class="vb-bar" id="topBar"></div>'
      + '<div id="wordZone" class="vb-zone" role="tabpanel" aria-labelledby="tab-' + tab + '">' + skeleton(6) + "</div>"
      + '<div class="vb-more" id="moreZone"></div>';

    bindTabs();
    if (tab === "words") renderWordBar(); else renderFeatureBar();
    load(true);
  }

  function bindTabs() {
    const list = $("tabs");
    if (!list) return;
    const tabs = Array.from(list.querySelectorAll('[role="tab"]'));
    const activate = (t) => {
      tab = t.dataset.t;
      store.set("vocabTab", tab);
      sfx.play("tap");
      renderShell();
      const again = document.querySelector('#tabs [data-t="' + tab + '"]');
      if (again) again.focus();
    };
    tabs.forEach((t) => {
      t.onclick = () => { if (t.dataset.t !== tab) activate(t); };
      t.onkeydown = (e) => {
        const i = tabs.indexOf(t);
        let n = -1;
        if (e.key === "ArrowRight") n = (i + 1) % tabs.length;
        else if (e.key === "ArrowLeft") n = (i - 1 + tabs.length) % tabs.length;
        else if (e.key === "Home") n = 0;
        else if (e.key === "End") n = tabs.length - 1;
        if (n >= 0) {
          e.preventDefault();
          tabs[n].focus();
          if (tabs[n].dataset.t !== tab) activate(tabs[n]);
        }
      };
    });
  }

  function searchBox(ph) {
    return '<div class="vb-search">'
      + '<label class="sr-only" for="searchInput">' + esc(ph) + "</label>"
      + '<span class="vb-search__ic" aria-hidden="true">' + icon("search", 16) + "</span>"
      + '<input class="input" id="searchInput" type="search" autocomplete="off" placeholder="' + esc(ph) + '">'
      + "</div>";
  }

  /* 单选 chip 组（radiogroup + 漫游 tabindex，方向键切换） */
  function selectChip(box, attr, value) {
    if (!box) return;
    Array.from(box.querySelectorAll(".chip")).forEach((c) => {
      const on = (c.dataset[attr] || "") === value;
      c.classList.toggle("active", on);
      c.setAttribute("aria-checked", on ? "true" : "false");
      c.tabIndex = on ? 0 : -1;
    });
  }
  function bindRadioKeys(box) {
    if (!box) return;
    box.addEventListener("keydown", (e) => {
      const items = Array.from(box.querySelectorAll('[role="radio"]'));
      const i = items.indexOf(document.activeElement);
      if (i < 0) return;
      let n = -1;
      if (e.key === "ArrowRight" || e.key === "ArrowDown") n = (i + 1) % items.length;
      else if (e.key === "ArrowLeft" || e.key === "ArrowUp") n = (i - 1 + items.length) % items.length;
      else if (e.key === "Home") n = 0;
      else if (e.key === "End") n = items.length - 1;
      if (n >= 0) { e.preventDefault(); items[n].focus(); items[n].click(); }
    });
  }

  function renderWordBar() {
    const bar = $("topBar");
    bar.innerHTML = '<div class="chips vb-decks" id="deckChips" role="radiogroup" aria-label="词库范围"></div>'
      + searchBox("搜索全部词库 · 单词/释义/音标…");
    apiGet("/api/decks").then((d) => {
      if (deck !== "collected" && !d.decks.some((x) => x.key === deck)) deck = d.decks[0].key;
      let chips = '<button type="button" class="chip' + (deck === "collected" ? " active" : "") + '" role="radio" aria-checked="' + (deck === "collected") + '" tabindex="' + (deck === "collected" ? "0" : "-1") + '" data-k="collected">'
        + icon("bookmark", 12) + " 生词本</button>";
      d.decks.forEach((x) => {
        const on = x.key === deck;
        chips += '<button type="button" class="chip' + (on ? " active" : "") + '" role="radio" aria-checked="' + on + '" tabindex="' + (on ? "0" : "-1") + '" data-k="' + x.key + '">'
          + esc(x.name) + " · 核心</button>";
      });
      $("deckChips").innerHTML = chips;
      document.querySelectorAll("#deckChips .chip").forEach((c) => {
        c.onclick = () => {
          deck = c.dataset.k; store.set("deck", deck);
          selectChip($("deckChips"), "k", deck);
          sfx.play("tap"); load(true);
        };
      });
      bindRadioKeys($("deckChips"));
      apiGet("/api/words/collected?limit=1").then((c) => {
        const el = document.querySelector('#deckChips [data-k="collected"]');
        if (el) el.textContent = "生词本 " + (c.total || 0);
      }).catch(() => {});
    }).catch(() => { $("deckChips").innerHTML = '<span class="vb-note">后端未连接</span>'; });
    // 2026-09 CEO 拍板: 基础/核心/提高三层全解锁, tier 保持 all(词卡自带分层徽章)
    bindSearch();
  }

  function renderFeatureBar() {
    $("topBar").innerHTML =
      searchBox(tab === "polysemy" ? "搜索单词/释义…" : "搜索词组/释义…")
      + (tab === "phrases" ? '<div class="chips vb-cats" id="catChips" role="radiogroup" aria-label="固定搭配分类"></div>' : "")
      + '<span class="pill faint vb-count">共 <b class="num" id="featTotal">0</b> 条</span>';
    if (tab === "phrases") {
      $("catChips").innerHTML = PHRASE_CATS.map(([k, l]) =>
        '<button type="button" class="chip mini' + (phraseCat === k ? " active" : "") + '" role="radio" aria-checked="' + (phraseCat === k) + '" tabindex="' + (phraseCat === k ? "0" : "-1") + '" data-c="' + k + '">' + l + "</button>").join("");
      document.querySelectorAll("#catChips .chip").forEach((c) => {
        c.onclick = () => {
          phraseCat = c.dataset.c;
          selectChip($("catChips"), "c", phraseCat);
          sfx.play("tap"); load(true);
        };
      });
      bindRadioKeys($("catChips"));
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
    if (reset) { offset = 0; words = []; $("wordZone").innerHTML = skeleton(6); }
    try {
      let d;
      if (tab === "words") {
        if (deck === "collected") {
          d = await apiGet("/api/words/collected?limit=" + PAGE + "&offset=" + offset
            + (searching ? "&q=" + encodeURIComponent(searching) : ""));
        } else {
          const base = "/api/words/" + deck;
          d = searching
            ? await apiGet(base + "/search?q=" + encodeURIComponent(searching))
            : await apiGet(base + "?limit=" + PAGE + "&offset=" + offset + "&tier=" + tier + "&sort=tier");
        }
      } else {
        const kind = tab === "polysemy" ? "polysemy" : tab === "phrases" ? "phrases" : "irregular";
        const ep = "/api/zsb/" + kind;
        const catQ = (kind === "phrases" && phraseCat && phraseCat !== "all") ? "&cat=" + encodeURIComponent(phraseCat) : "";
        d = await apiGet(ep + "?limit=" + PAGE + "&offset=" + offset + catQ + (searching ? "&q=" + encodeURIComponent(searching) : ""));
        d.words = d.items || [];
      }
      const list = d.words || [];
      totalCount = searching ? d.count || d.total : d.total;
      words = reset ? list : words.concat(list);
      offset = words.length;
      if (tab !== "words" && $("featTotal")) $("featTotal").textContent = d.total;
      render();
    } catch (e) {
      const zone = $("wordZone");
      if (!zone) return;
      zone.innerHTML = stateHTML("error", "加载失败", e.message, '<button type="button" class="btn" id="vbRetry">重试</button>');
      const rb = $("vbRetry");
      if (rb) rb.onclick = () => { load(true); };
    }
  }

  function render() {
    if (!words.length) {
      $("wordZone").innerHTML = stateHTML("empty", "没找到", searching ? "换个关键词试试" : "");
      $("moreZone").innerHTML = "";
      return;
    }
    if (tab === "irregular") {
      // 必背变形：按 高频不规则复数 / 高频不规则动词 / 不规则比较级最高级 分组
      const groups = {};
      words.forEach((w) => { (groups[w.group] = groups[w.group] || []).push(w); });
      let gh = '<div class="vb-tip">每张卡都有依据：卡片上的 “真题 × N” = 该词形在浙江历年真题中出现的总次数，数字越大越优先背；标 “教材级” 的真题暂未出现，但在浙江考纲词库内，照样要背。选词填空(15选10)考的就是这些变形。</div>';
      Object.keys(groups).forEach((g) => {
        gh += '<h2 class="vb-group">' + esc(g) + " · " + groups[g].length + " 条</h2>"
          + '<div class="word-grid">' + groups[g].map((w) => irregularCard(w)).join("") + "</div>";
      });
      $("wordZone").innerHTML = gh;
    } else {
      let html = (tab === "phrases" && phraseCat !== "all" && PHRASE_TIPS[phraseCat])
        ? '<div class="vb-tip">' + PHRASE_TIPS[phraseCat] + "</div>"
        : "";
      html += '<div class="word-grid">';
      words.forEach((w, i) => {
        if (tab === "polysemy") html += polyCard(w, i);
        else if (tab === "phrases") html += phraseCard(w, i);
        else html += wordCard(w, i);
      });
      $("wordZone").innerHTML = html + "</div>";
    }
    $("moreZone").innerHTML = (!searching && offset < totalCount)
      ? '<button type="button" class="btn" id="moreBtn">加载更多（已看 ' + offset + " / " + totalCount + " 词 · 全量词库）</button>"
      : '<p class="vb-note">' + (searching ? "共匹配 " + totalCount + " 条（全量词库）" : "共 " + totalCount + " 词（全量词库；背单词只从核心池取词）") + "</p>";
    if ($("moreBtn")) $("moreBtn").onclick = () => load(false);
    document.querySelectorAll(".word-card__open[data-i]").forEach((el) => {
      el.onclick = () => openWord(words[parseInt(el.dataset.i, 10)]);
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

  function collectBtn(i) {
    return deck === "collected"
      ? '<button type="button" class="word-del" data-i="' + i + '" title="移出生词本" aria-label="移出生词本">' + icon("trash", 13) + "</button>"
      : '<button type="button" class="word-col" data-i="' + i + '" title="加入生词本" aria-label="加入生词本">' + icon("bookmark", 13) + "</button>";
  }

  function wordCard(w, i) {
    return '<div class="card word-card" data-i="' + i + '">'
      + '<button type="button" class="word-card__open" data-i="' + i + '">'
      + '<span class="w-word">' + (w.mnemonic ? '<span class="mn-dot" title="有记忆法" aria-hidden="true"></span>' : "")
      + '<span class="' + mcWordClass(w.multiclass) + '">' + esc(w.word) + "</span>" + tierBadge(w.tier_key) + "</span>"
      + '<span class="w-ph">/' + esc(mainPhonetic(w.phonetic)) + "/</span>"
      + '<span class="w-mean">' + esc(w.meaning || "") + countBadge(w.countability) + pluralBadge(w.plural) + multiclassBadge(w.multiclass) + "</span>"
      + "</button>"
      + collectBtn(i)
      + "</div>";
  }

  function polyCard(w, i) {
    return '<div class="card word-card" data-i="' + i + '">'
      + '<button type="button" class="word-card__open" data-i="' + i + '">'
      + '<span class="w-word">' + icon("eye", 14) + '<span class="' + mcWordClass(w.multiclass) + '">' + esc(w.word) + "</span></span>"
      + '<span class="w-ph">常见义：<s class="dim">' + esc(w.common || "") + "</s></span>"
      + '<span class="w-mean w-mean--gold">考点义：' + esc(w.uncommon || "") + "</span>"
      + "</button>"
      + '<button type="button" class="w-ex" data-i="' + i + '" title="播放例句">' + coloredWords(w.example || "", w.example_roles)
      + '<span class="w-ex__ic" aria-hidden="true">' + icon("volume", 12) + "</span></button>"
      + (w.example_cn ? '<span class="w-cn">' + esc(w.example_cn) + "</span>" : "")
      + collectBtn(i)
      + "</div>";
  }

  function irregularCard(w) {
    return '<div class="card irr-card">'
      + '<div class="irr-en">' + esc(w.en)
      + (w.freq
        ? '<span class="pill blue" title="该词形在浙江专升本真题中出现的总次数">真题×' + w.freq + "</span>"
        : '<span class="pill gold" title="在浙江考纲词库内，真题暂未出现，教材必背">教材级</span>')
      + "</div>"
      + '<div class="irr-zh">' + esc(w.zh) + "</div>"
      + (w.tip ? '<div class="irr-tip">' + icon("bulb", 12) + " " + esc(w.tip) + "</div>" : "")
      + (w.note ? '<div class="irr-note">' + icon("book-open", 13) + " " + esc(w.note) + "</div>" : "")
      + "</div>";
  }
  function phraseCard(w, i) {
    return '<div class="card word-card" data-i="' + i + '">'
      + '<button type="button" class="word-card__open" data-i="' + i + '">'
      + '<span class="w-word w-word--link">' + icon("link", 14) + esc(w.phrase)
      + (w.freq ? '<span class="pill blue" title="该句型在浙江专升本真题中出现的总次数">真题×' + w.freq + "</span>" : "")
      + "</span>"
      + '<span class="w-mean">' + esc(w.meaning || "") + countBadge(w.countability) + pluralBadge(w.plural) + multiclassBadge(w.multiclass) + "</span>"
      + "</button>"
      + '<button type="button" class="w-ex" data-i="' + i + '" title="播放例句">' + coloredWords(w.example || "", w.example_roles)
      + '<span class="w-ex__ic" aria-hidden="true">' + icon("volume", 12) + "</span></button>"
      + (w.example_cn ? '<span class="w-cn">' + esc(w.example_cn) + "</span>" : "")
      + (w.note ? '<div class="vb-note vb-note--tip">' + icon("bulb", 12) + " " + esc(w.note) + "</div>" : "")
      + collectBtn(i)
      + "</div>";
  }

  function bindFeatureActions() {
    document.querySelectorAll(".word-card .w-ex").forEach((el) => {
      el.onclick = () => { speak(el.textContent.trim()); };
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
      btn.innerHTML = icon("check", 13);
      if (r && r.collected === false) { toast("已在生词本/复习队列", "", 1800); }
      else { btn.classList.add("on"); toast("已加入生词本", "ok", 1800); }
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
      if (card) card.classList.add("is-removing");
      setTimeout(render, 200);
      apiGet("/api/words/collected?limit=1").then((cc) => {
        const el = document.querySelector('#deckChips [data-k="collected"]');
        if (el) el.textContent = "生词本 " + (cc.total || 0);
      }).catch(() => {});
      toast("已移出生词本", "");
      sfx.play("tap");
    } catch (e) { toast(e.message, "err"); }
  }

  /* ---------- 单词详情弹层（VF.dialog：Esc / 焦点归还 / <768 底部整屏 sheet） ---------- */
  function openWord(w) {
    const wordText = w.word || w.phrase || "";
    const ph = mainPhonetic(w.phonetic) || (tab === "polysemy" ? (w.common || "") : "");
    const meaningBlock = tab === "polysemy"
      ? '<div class="vb-panel">'
        + '<div class="vb-panel__k">常见义：' + esc(w.common || "") + "</div>"
        + '<div class="vb-panel__v">考点义：' + esc(w.uncommon || "") + "</div>"
        + "</div>"
      : '<p class="vb-word__mean"><b>' + esc(w.meaning || "") + "</b></p>";
    const body = '<div class="vb-word">'
      + '<div class="vb-word__meta"><span class="pill blue">' + esc(deck === "collected" ? "生词本" : deck)
      + (w.tier ? " · " + esc(w.tier) : "") + "</span></div>"
      + (ph ? '<p class="vb-word__ph">' + esc(ph) + "</p>" : "")
      + '<div class="vb-word__play">'
      + '<button type="button" class="btn" id="mPlay">' + icon("volume", 15) + "常速</button>"
      + '<button type="button" class="btn" id="mPlaySlow">' + icon("headphones", 15) + "慢速 -30%</button>"
      + "</div>"
      + meaningBlock
      + '<div id="mDetail"></div>'
      + (w.example
        ? '<div class="fc-block mt8"><div class="vb-row"><div class="grow">' + coloredWords(w.example, w.example_roles) + "</div>"
          + '<button type="button" class="icon-btn" id="mPlayEx" title="播放例句" aria-label="播放例句">' + icon("volume", 14) + "</button></div>"
          + (w.example_cn ? '<div class="b-cn">' + esc(w.example_cn) + "</div>" : "") + "</div>"
        : "")
      + (w.mnemonic ? '<div class="fc-block fc-mnemonic mt8"><div class="b-t">' + icon("bulb", 13) + "记忆法</div>" + esc(w.mnemonic) + "</div>" : "")
      + '<div id="mAi"></div>'
      + '<div class="vb-word__acts">'
      + '<button type="button" class="btn" id="mAiBtn">' + icon("sparkles", 15) + "AI 讲解</button>"
      + '<a class="btn" href="/pronounce?word=' + encodeURIComponent(wordText) + '">' + icon("mic", 14) + "练发音</a>"
      + (deck === "collected"
        ? '<button type="button" class="btn" id="mDelCol">' + icon("trash", 14) + "移出生词本</button>"
        : '<button type="button" class="btn" id="mAddCol">' + icon("bookmark", 14) + "加入生词本</button>")
      + "</div></div>";

    const dlg = VF.dialog.open({
      title: wordText,
      body: body,
      actions: [{ label: "关闭", value: "close", variant: "secondary" }],
    });
    const seq = ++wordSeq;
    dlg.classList.add("vb-dialog");
    const onBackdrop = (e) => { if (e.target === dlg) dlg.close(); };
    dlg.addEventListener("click", onBackdrop);
    dlg.addEventListener("close", () => {
      dlg.classList.remove("vb-dialog");
      dlg.removeEventListener("click", onBackdrop);
      document.body.classList.remove("vb-dialog-open");
    }, { once: true });
    document.body.classList.add("vb-dialog-open");

    dlg.querySelector("#mPlay").onclick = () => speak(w.word || w.phrase);
    dlg.querySelector("#mPlaySlow").onclick = () => speak(w.word || w.phrase, { rate: "-30%" });
    const exBtn = dlg.querySelector("#mPlayEx");
    if (exBtn) exBtn.onclick = () => speak(w.example);
    apiGet("/api/vocab/detail?word=" + encodeURIComponent(wordText)).then((dd) => {
      if (seq !== wordSeq) return;
      const z = dlg.querySelector("#mDetail");
      if (!z) return;
      let h = "";
      const exs = (dd.examples || []).filter((e) => (e.en || "").trim() !== (w.example || "").trim());
      if (exs.length) {
        h += '<div class="fc-block mt8"><div class="b-t">' + icon("book", 13) + "更多真实例句 · 语境里记"
          + (exs.some((e) => e.src === "真题") ? ' <span class="pill red mini">含真题</span>' : "") + "</div>"
          + exs.map((e) => '<div class="ref-ex"><div class="grow"><div>' + esc(e.en) + "</div>"
            + (e.cn ? '<div class="b-cn">' + esc(e.cn) + "</div>" : "")
            + (e.src === "真题" ? '<div class="vb-tag-danger">真题例句</div>' : "")
            + '</div><button type="button" class="icon-btn vx-listen" data-t="' + esc(e.en) + '" title="播放例句" aria-label="播放例句">' + icon("volume", 14) + "</button></div>").join("")
          + "</div>";
      }
      if (dd.collocations && dd.collocations.length) h += '<div class="fc-block fc-coll mt8"><div class="b-t">' + icon("layers", 13) + "常考搭配"
        + (dd.collocations.some((x) => x.src === "真题") ? ' <span class="pill red mini">真题高频</span>' : "") + "</div>"
        + dd.collocations.slice(0, 8).map((x) => '<div class="coll-row' + (x.src === "真题" ? " wz" : "") + '"><span class="coll-p">' + esc(x.p) + '</span><span class="coll-m">' + esc(x.m) + "</span></div>").join("") + "</div>";
      if (dd.polysemy) h += '<div class="vb-panel mt8"><div class="vb-panel__k">常见义：' + esc(dd.polysemy.common) + '</div><div class="vb-panel__v">考点僻义：' + esc(dd.polysemy.uncommon) + "</div></div>";
      if (dd.affix && (dd.affix.prefix || dd.affix.suffix)) {
        h += '<div class="fc-block fc-affix mt8"><div class="b-t">' + icon("layers", 13) + "词根词缀</div><div class=\"affix-row\">"
          + (dd.affix.prefix ? '<span class="afx pre">' + esc(dd.affix.prefix) + "<i>" + esc(dd.affix.prefix_mean) + "</i></span>" : "")
          + '<span class="afx root">' + esc(dd.affix.root)
          + (dd.affix.root_mean ? "<i>" + esc(dd.affix.root_mean) + "</i>" : "") + "</span>"
          + (dd.affix.suffix ? '<span class="afx suf">' + esc(dd.affix.suffix) + "<i>" + esc(dd.affix.suffix_mean) + "</i></span>" : "")
          + "</div></div>";
      }
      if (dd.related && dd.related.length) h += '<div class="fc-block fc-related mt8"><div class="b-t">' + icon("link", 13) + "派生词 · 一起记</div><div class=\"chips afx-chips\">" + dd.related.map((rw) => '<span class="chip mini">' + esc(rw) + "</span>").join("") + "</div></div>";
      if (dd.homophone) h += '<div class="fc-block fc-homophone mt8"><div class="b-t">' + icon("zap", 13) + "谐音记 · " + esc(dd.homophone.phon || "") + "</div>"
        + esc(dd.homophone.text) + "</div>";
      if (dd.word_forms) h += '<div class="fc-block fc-forms mt8"><div class="b-t">' + icon("layers", 13) + "单词变形（词性转换）</div>"
        + '<div class="wf-grid">'
        + dd.word_forms.forms.map((x) =>
          '<span class="wf-chip wf-' + (String(x.pos || "").indexOf("v.") === 0 ? "v" : String(x.pos || "").indexOf("n.") === 0 ? "n" : String(x.pos || "").indexOf("adj.") === 0 ? "a" : String(x.pos || "").indexOf("adv.") === 0 ? "ad" : "o") + '">'
          + '<span class="wf-pos">' + esc(x.pos) + '</span><span class="wf-w">' + esc(x.form) + "</span>"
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
    const mDelCol = dlg.querySelector("#mDelCol");
    if (mDelCol) mDelCol.onclick = async () => {
      try {
        const wk = w.word || w.phrase || "";
        await apiDel("/api/words/collected/" + encodeURIComponent(wk));
        dlg.close();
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
    const mAddCol = dlg.querySelector("#mAddCol");
    if (mAddCol) mAddCol.onclick = async () => {
      try {
        const r = await apiPost("/api/words/collect", { word: w.word || w.phrase || "", source: "词库" });
        mAddCol.innerHTML = icon("check", 14) + " 已加入生词本";
        mAddCol.disabled = true;
        toast(r && r.collected === false ? "已在生词本/复习队列" : "已加入生词本", "ok", 1800);
        apiGet("/api/words/collected?limit=1").then((cc) => {
          const el = document.querySelector('#deckChips [data-k="collected"]');
          if (el) el.textContent = "生词本 " + (cc.total || 0);
        }).catch(() => {});
      } catch (e) { toast(e.message || "加入失败", "err"); }
    };
    dlg.querySelector("#mAiBtn").onclick = async () => {
      const z = dlg.querySelector("#mAi");
      if (!z) return;
      z.innerHTML = '<div class="vb-panel mt8">' + icon("sparkles", 15) + " AI 正在讲这个词…</div>";
      try {
        const r = await apiPost("/api/ai/explain/word", { word: w.word || w.phrase || "", phonetic: w.phonetic || "", meaning: w.meaning || w.uncommon || "" });
        const text = r.explain || r.explanation || r.text || r.answer || "";
        z.innerHTML = '<div class="vb-panel mt8"><div class="vb-panel__t">' + icon("sparkles", 15) + "AI 讲解</div>"
          + '<div class="vb-panel__b">' + esc(text) + "</div></div>";
      } catch (e) { z.innerHTML = '<div class="vb-panel vb-panel--bad mt8">' + esc(e.message) + "</div>"; }
    };
  }

  {
    const urlTab = qs.get("tab");
    tab = urlTab ? urlTab : store.get("vocabTab", tab);
    if (!["words", "polysemy", "phrases", "irregular"].includes(tab)) tab = "words";
  }
  renderShell();
})();

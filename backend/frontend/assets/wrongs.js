/* 错题本 — 待练/已掌握 · 重练（连对 2 次掌握）· 拍照 OCR · 手动录入 · AI 讲解 */
(function () {
  const app = $("app");
  let tab = "todo"; // todo | done
  let catFilter = ""; // 题型/考点筛选（全部为空）
  let reasonFilter = ""; // P1-5 错因筛选
  let srcFilter = new URLSearchParams(location.search).get("src") || ""; // P2-3 只看某卷的错题
  let items = [];
  let counts = { todo: "", done: "" }; // 重绘时沿用屏幕上的数字，避免闪空
  // P1-2/3: 教程与语法考点目录缓存(weakZone 与卡片按钮用)
  let tutByCat = null;   // {category: tutorialId}
  let gCatSet = null;    // Set<语法考点>
  const REASON_META = {
    vocab: { label: "词不认识", ic: "book" },
    grammar: { label: "语法不会", ic: "target" },
    logic: { label: "逻辑没懂", ic: "alert" },
    careless: { label: "粗心", ic: "eye" },
  };
  function reasonPill(r) {
    const m = REASON_META[r];
    return m ? '<span class="pill faint" title="错因标记">' + icon(m.ic, 12) + " " + m.label + "</span>" : "";
  }

  /* ---------- 小工具（骨架 / 状态 / 菜单） ---------- */
  const MORE_ICON = '<svg class="ic" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="5" cy="12" r="1.3" fill="currentColor" stroke="none"/><circle cx="12" cy="12" r="1.3" fill="currentColor" stroke="none"/><circle cx="19" cy="12" r="1.3" fill="currentColor" stroke="none"/></svg>';

  function skeleton() {
    return '<div class="wr-skel" role="status" aria-busy="true" aria-label="加载中">'
      + '<div class="wr-skel__card"></div><div class="wr-skel__card"></div><div class="wr-skel__card"></div>'
      + "</div>";
  }
  function stateHTML(kind, title, reason, action) {
    if (window.VF && VF.ui && VF.ui.state) return VF.ui.state(kind, { title: title, reason: reason, action: action });
    return emptyState(kind === "error" ? "alert" : "check", title, reason);
  }

  function menuListFor(trigger) {
    const id = trigger && trigger.getAttribute("aria-controls");
    return id ? document.getElementById(id) : null;
  }
  function closeMenu(trigger) {
    const list = menuListFor(trigger);
    if (!list) return;
    list.hidden = true;
    trigger.setAttribute("aria-expanded", "false");
    const wrap = trigger.closest(".wr-menu");
    if (wrap) wrap.classList.remove("is-open");
  }
  function closeAllMenus(except) {
    document.querySelectorAll("[data-menu-trigger]").forEach((t) => { if (t !== except) closeMenu(t); });
  }
  function openMenu(trigger, focusFirst) {
    const list = menuListFor(trigger);
    if (!list) return;
    closeAllMenus(trigger);
    list.hidden = false;
    trigger.setAttribute("aria-expanded", "true");
    const wrap = trigger.closest(".wr-menu");
    if (wrap) wrap.classList.add("is-open");
    if (focusFirst) {
      const first = list.querySelector('[role="menuitem"],[role="menuitemradio"]');
      if (first) first.focus();
    }
  }
  function menuItems(list) {
    return Array.from(list.querySelectorAll('[role="menuitem"],[role="menuitemradio"]'));
  }
  document.addEventListener("click", (e) => {
    const t = e.target;
    if (!t || !t.closest) return;
    const trigger = t.closest("[data-menu-trigger]");
    if (trigger) {
      e.preventDefault();
      if (trigger.getAttribute("aria-expanded") === "true") closeMenu(trigger);
      else openMenu(trigger, false);
      return;
    }
    if (t.closest(".wr-menu__item")) { closeAllMenus(); return; }
    if (!t.closest(".wr-menu")) closeAllMenus();
  });
  document.addEventListener("keydown", (e) => {
    const t = e.target;
    if (!t || !t.closest) return;
    const trigger = t.closest("[data-menu-trigger]");
    if (trigger && e.key === "ArrowDown") {
      e.preventDefault();
      openMenu(trigger, true);
      return;
    }
    const list = t.closest(".wr-menu__list");
    if (!list) return;
    const items = menuItems(list);
    if (!items.length) return;
    const owner = document.querySelector('[aria-controls="' + list.id + '"]');
    if (e.key === "Escape") {
      e.preventDefault();
      if (owner) { closeMenu(owner); owner.focus(); }
      return;
    }
    if (e.key === "Tab") { if (owner) closeMenu(owner); return; }
    const i = items.indexOf(t);
    if (i < 0) return;
    let n = -1;
    if (e.key === "ArrowDown") n = (i + 1) % items.length;
    else if (e.key === "ArrowUp") n = (i - 1 + items.length) % items.length;
    else if (e.key === "Home") n = 0;
    else if (e.key === "End") n = items.length - 1;
    if (n >= 0) { e.preventDefault(); items[n].focus(); }
  });

  function setTypeLabel() {
    const v = $("typeVal");
    if (v) v.textContent = catFilter || "全部题型";
  }
  function syncTypeMenu() {
    document.querySelectorAll("#typeMenu [data-v]").forEach((x) => {
      x.setAttribute("aria-checked", x.dataset.v === catFilter ? "true" : "false");
    });
  }
  function setReasonLabel() {
    const v = $("reasonVal");
    if (!v) return;
    v.textContent = (reasonFilter && REASON_META[reasonFilter]) ? REASON_META[reasonFilter].label : "全部";
  }
  function syncReasonMenu() {
    document.querySelectorAll("#reasonChips [data-r]").forEach((x) => {
      x.setAttribute("aria-checked", (x.dataset.r || "") === reasonFilter ? "true" : "false");
    });
  }

  /* ---------- 工具栏 ---------- */
  function typeMenuHTML() {
    return '<div class="wr-menu" id="typeDD">'
      + '<button type="button" class="wr-filter" id="typeBtn" data-menu-trigger aria-haspopup="menu" aria-expanded="false" aria-controls="typeMenu" aria-label="题型筛选">'
      + '<span class="wr-filter__ic" aria-hidden="true">' + icon("layers", 14) + "</span>"
      + '<span class="wr-filter__v" id="typeVal">' + (catFilter ? esc(catFilter) : "全部题型") + "</span>"
      + icon("chevD", 14) + "</button>"
      + '<div class="wr-menu__list" id="typeMenu" role="menu" aria-labelledby="typeBtn" hidden>'
      + '<button type="button" role="menuitemradio" class="wr-menu__item" data-v="" aria-checked="' + (!catFilter) + '">全部题型</button>'
      + ZSB_TYPES.map((t) => '<button type="button" role="menuitemradio" class="wr-menu__item" data-v="' + esc(t) + '" aria-checked="' + (catFilter === t) + '">' + esc(t) + "</button>").join("")
      + "</div></div>";
  }
  function reasonMenuHTML() {
    const cur = (reasonFilter && REASON_META[reasonFilter]) ? REASON_META[reasonFilter].label : "全部";
    return '<div class="wr-menu" id="reasonDD">'
      + '<button type="button" class="wr-filter" id="reasonBtn" data-menu-trigger aria-haspopup="menu" aria-expanded="false" aria-controls="reasonChips" aria-label="错因筛选">'
      + '<span class="wr-filter__ic" aria-hidden="true">' + icon("tag", 14) + "</span>"
      + '<span class="wr-filter__v" id="reasonVal">' + cur + "</span>"
      + icon("chevD", 14) + "</button>"
      + '<div class="wr-menu__list" id="reasonChips" role="menu" aria-labelledby="reasonBtn" hidden>'
      + '<button type="button" role="menuitemradio" class="wr-menu__item" data-r="" aria-checked="' + (!reasonFilter) + '">全部</button>'
      + Object.keys(REASON_META).map((r) => '<button type="button" role="menuitemradio" class="wr-menu__item" data-r="' + r + '" aria-checked="' + (reasonFilter === r) + '">'
        + icon(REASON_META[r].ic, 12) + " " + REASON_META[r].label + "</button>").join("")
      + "</div></div>";
  }

  function renderShell() {
    const tabId = tab === "todo" ? "tabTodo" : "tabDone";
    app.innerHTML = '<header class="wr-head">'
      + '<h1>错题本</h1>'
      + '<p class="wr-sub">练习答错自动收录 · 连续答对 2 次标记掌握</p>'
      + "</header>"
      + '<div class="wr-toolbar">'
      + '<div class="wr-tabs" id="tabs" role="tablist" aria-label="错题状态">'
      + '<button type="button" class="tab" id="tabTodo" role="tab" data-t="todo" aria-selected="' + (tab === "todo") + '" aria-controls="listZone" tabindex="' + (tab === "todo" ? "0" : "-1") + '">待练 <span class="num" id="todoN">' + esc(counts.todo) + "</span></button>"
      + '<button type="button" class="tab" id="tabDone" role="tab" data-t="done" aria-selected="' + (tab === "done") + '" aria-controls="listZone" tabindex="' + (tab === "done" ? "0" : "-1") + '">已掌握 <span class="num" id="doneN">' + esc(counts.done) + "</span></button>"
      + "</div>"
      + '<div class="wr-filters">' + typeMenuHTML() + reasonMenuHTML() + "</div>"
      + '<div class="wr-tools">'
      + '<button type="button" class="btn" id="photoBtn">' + icon("camera", 15) + "拍照录入</button>"
      + '<button type="button" class="btn" id="pasteBtn" title="截图后直接 Ctrl+V 粘贴">' + icon("clipboard", 15) + "粘贴截图</button>"
      + '<button type="button" class="btn" id="manualBtn">' + icon("plus", 15) + "手动录入</button>"
      + '<input type="file" id="photoInput" accept="image/*" multiple class="hidden">'
      + "</div></div>"
      + '<div class="wr-bulk hidden" id="bulkBar" role="region" aria-label="批量操作">'
      + '<button type="button" class="btn wr-danger hidden" id="bulkDelBtn">' + icon("trash", 15) + ' 删除选中 <span id="bulkCnt">0</span></button>'
      + '<button type="button" class="btn btn-ghost" id="bulkClear">取消选择</button>'
      + "</div>"
      + '<div id="weakZone" class="wr-weak"></div>'
      + '<div id="listZone" class="wr-listzone" role="tabpanel" aria-labelledby="' + tabId + '">' + skeleton() + "</div>";

    bindTabs();
    document.querySelectorAll("#typeMenu [data-v]").forEach((b) => {
      b.onclick = () => {
        catFilter = b.dataset.v;
        setTypeLabel();
        syncTypeMenu();
        sfx.play("tap");
        load();
      };
    });
    document.querySelectorAll("#reasonChips [data-r]").forEach((b) => {
      b.onclick = () => {
        reasonFilter = b.dataset.r || "";
        setReasonLabel();
        syncReasonMenu();
        sfx.play("tap");
        load();
      };
    });
    $("photoBtn").onclick = () => $("photoInput").click();
    $("pasteBtn").onclick = () => toast("截图后按 Ctrl/Cmd + V 直接粘贴，或点「拍照录入」选图片", "", 3200);
    $("photoInput").onchange = uploadPhoto;
    $("manualBtn").onclick = showManual;
    $("bulkClear").onclick = () => {
      document.querySelectorAll(".bulk-sel:checked").forEach((x) => { x.checked = false; });
      bulkRefresh();
    };
    ensureCatalogs();
    loadWeak();
    load();
  }

  function bindTabs() {
    const list = $("tabs");
    if (!list) return;
    const tabs = Array.from(list.querySelectorAll('[role="tab"]'));
    const activate = (t) => {
      tab = t.dataset.t;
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

  /* P1-2/3 目录缓存: 教程 category→id 映射 + 语法考点集合(一次拉取) */
  function ensureCatalogs() {
    if (tutByCat === null) {
      apiGet("/api/grammar/tutorials").then((d) => {
        const m = {};
        (d.tutorials || []).forEach((t) => { if (t.category && m[t.category] === undefined) m[t.category] = t.id; });
        tutByCat = m;
        renderList(); // 卡片上的「去补课」按钮依赖映射, 到位后重绘
      }).catch(() => { tutByCat = {}; });
    }
    if (gCatSet === null) {
      apiGet("/api/practice/grammar/categories").then((d) => {
        gCatSet = new Set(d.categories || []);
        renderList();
      }).catch(() => { gCatSet = new Set(); });
    }
  }

  /* P1-1 薄弱网·考点聚合榜 + P1-5 错因筛选 */
  async function loadWeak() {
    const zone = $("weakZone");
    if (!zone) return;
    zone.innerHTML = "";
    try {
      const [st] = await Promise.all([apiGet("/api/wrongs/stats")]);
      const cats = (st.by_category || []).filter((x) => x.unmastered > 0);
      let h = "";
      // P2-3: 从真题卷跳来的「本卷错题」视图提示
      if (srcFilter) {
        h += '<div class="wr-src">'
          + '<span class="wr-src__t">' + icon("eye", 13) + " 只看这份卷的错题：<b>" + esc(srcFilter.slice(0, 46)) + "</b></span>"
          + '<a class="btn btn-ghost wr-src__x" href="/wrongs">' + icon("x", 13) + " 清除</a></div>";
      }
      if (cats.length) {
        h += '<section class="card wr-weakcard">'
          + '<div class="wr-weakcard__head">'
          + '<h2 class="wr-weakcard__title">' + icon("alert", 15) + "薄弱考点</h2>"
          + '<p class="wr-weakcard__note">· 错得最多 = 补课优先级 · 点考点只看它</p></div>'
          + '<div class="chips">'
          + cats.slice(0, 8).map((x) => '<button type="button" class="chip' + (catFilter === x.category ? " active" : "") + '" data-wk="' + esc(x.category) + '" aria-pressed="' + (catFilter === x.category) + '">'
            + esc(x.category) + ' <b class="num">' + x.unmastered + "</b></button>").join("")
          + "</div></section>";
      }
      zone.innerHTML = h;
      zone.querySelectorAll("[data-wk]").forEach((c) => {
        c.onclick = () => {
          catFilter = c.dataset.wk;
          zone.querySelectorAll("[data-wk]").forEach((x) => {
            const on = x === c;
            x.classList.toggle("active", on);
            x.setAttribute("aria-pressed", on ? "true" : "false");
          });
          setTypeLabel();
          syncTypeMenu();
          sfx.play("tap");
          load();
        };
      });
    } catch (e) { zone.innerHTML = ""; }
  }

  async function load() {
    try {
      const mastered = tab === "done" ? 1 : 0;
      const catQ = catFilter ? "&category=" + encodeURIComponent(catFilter) : "";
      const rsnQ = reasonFilter ? "&reason=" + encodeURIComponent(reasonFilter) : "";
      const sdQ = srcFilter ? "&source_desc=" + encodeURIComponent(srcFilter) : "";
      const [d, dDone] = await Promise.all([
        apiGet("/api/wrongs?mastered=" + mastered + "&limit=100" + catQ + rsnQ + sdQ),
        apiGet("/api/wrongs?mastered=" + (1 - mastered) + "&limit=1" + catQ + rsnQ + sdQ),
      ]);
      items = d.items;
      if (tab === "todo") { counts.todo = d.total; counts.done = dDone.total; }
      else { counts.done = d.total; counts.todo = dDone.total; }
      const tn = $("todoN"); if (tn) tn.textContent = counts.todo;
      const dn = $("doneN"); if (dn) dn.textContent = counts.done;
      renderList();
    } catch (e) {
      const zone = $("listZone");
      if (!zone) return;
      zone.innerHTML = stateHTML("error", "加载失败", e.message, '<button type="button" class="btn" id="wrRetry">重试</button>');
      const rb = $("wrRetry");
      if (rb) rb.onclick = () => { load(); };
    }
  }

  function renderList() {
    const zone = $("listZone");
    if (!zone) return;
    if (!items.length) {
      zone.innerHTML = tab === "todo"
        ? stateHTML("empty", "没有待练错题", "去练习刷题，答错会自动收进来")
        : stateHTML("empty", "还没有掌握的错题", "待练区连对 2 次就会毕业到这里");
      return;
    }
    let html = '<div class="wrong-list wr-list">';
    items.forEach((w) => { html += wrongCard(w); });
    zone.innerHTML = html + "</div>";
    items.forEach((w) => bindCard(w));
  }

  function wrongCard(w) {
    // 题号从题干前缀提取（"6. According to..." → no=6）
    const qm = (w.question || "").match(/^(\d{1,3})\s*[.、．)）]\s*/);
    const qNo = qm ? qm[1] : "";
    const stem = qm ? w.question.slice(qm[0].length) : (w.question || "");

    // 答题卡选项：正确打勾、你选错打叉、其余空框（图形 + 文字，不只靠颜色）
    let opts = "";
    if (w.options && Object.keys(w.options).length) {
      opts = '<div class="ep-options">' + optKeys(w.options).map((k) => {
        let cls = "ep-opt";
        let mark = "";
        let tag = "";
        if (k === w.correct_answer) { cls += " correct"; mark = icon("check", 11); tag = "正确答案"; }
        else if (k === w.user_answer) { cls += " wrong"; mark = icon("x", 11); tag = "你选"; }
        else cls += " missed";
        return '<div class="' + cls + '">'
          + '<span class="ep-box" aria-hidden="true">' + mark + "</span>"
          + '<b class="ep-key">' + k + ".</b>"
          + '<span class="ep-text">' + linkWords(w.options[k]) + "</span>"
          + (tag ? '<span class="sr-only">' + tag + "</span>" : "")
          + "</div>";
      }).join("") + "</div>";
    }

    let dots = "";
    for (let i = 0; i < 2; i++) dots += "<i class='" + (i < (w.correct_count || 0) ? "on" : "") + "'></i>";

    // 卡片操作：重练/删除常显，其余收进 c-menu（移动端必需）
    let menu = "";
    const mi = (act, ic, label, title) => '<button type="button" role="menuitem" class="wr-menu__item" data-act="' + act + '"'
      + (title ? ' title="' + title + '"' : "") + ">" + icon(ic, 14) + "<span>" + label + "</span></button>";
    if (tutByCat && tutByCat[w.category]) menu += mi("tutorial", "book", "去补课", "先去把这道题背后的语法点学会, 再回来练");
    if (gCatSet && w.category && gCatSet.has(w.category) && !w.mastered) menu += mi("practice3", "target", "同考点加练", "同考点再做 3 题, 把断点打熟");
    menu += mi("ai", "sparkles", "AI 讲解", "");
    menu += mi("reason", "tag", "标错因", "这次错在哪个环节? 标记后错题可按错因筛");

    return '<article class="card wrong-card wr-card" id="w' + w.id + '">'
      + '<div class="wc-head">'
      + '<label class="sel-box" title="选择这条"><input type="checkbox" class="bulk-sel" value="' + w.id + '" aria-label="选择这条错题"></label>'
      + (w.category ? '<span class="pill blue">' + esc(w.category) + "</span>" : "")
      + (w.source_desc ? '<span class="pill wr-pill-src">' + esc(w.source_desc) + "</span>" : "")
      + reasonPill(w.reason)
      + (w.mastered ? '<span class="pill green">已掌握</span>' : "")
      + '<span class="grow"></span>'
      + '<span class="master-dots" title="连对进度" aria-hidden="true">' + dots + "</span></div>"
      // 试卷纸
      + '<div class="exam-paper">'
      + (w.context
        ? '<div class="ep-material"><button type="button" class="ctx-toggle ep-mat-toggle" data-ctx="w' + w.id + '" aria-expanded="false" aria-controls="ctx' + w.id + '">'
          + icon("book", 13) + " 阅读材料 <span class='ctx-arrow' aria-hidden='true'>" + icon("chevD", 12) + "</span></button>"
          + '<div class="ctx-body ep-mat-body hidden" id="ctx' + w.id + '">'
          + linkWords(w.context, false).replace(/\n/g, "<br>") + "</div></div>"
        : "")
      + '<div class="ep-question">'
      + (qNo ? '<span class="ep-no">' + qNo + ".</span>" : "")
      + '<span class="ep-stem">' + linkWords(stem) + "</span></div>"
      + opts
      + '<div class="ep-grade">'
      + '<span class="g-ok">正确答案<b>' + esc(w.correct_answer || "—") + "</b></span>"
      + (w.user_answer ? '<span class="g-no">你选<b>' + esc(w.user_answer) + "</b></span>" : "")
      + '<span class="g-right">连对<b>' + (w.correct_count || 0) + "/2</b></span>"
      + "</div>"
      + (w.explanation
        ? '<div class="ep-note"><b>解析</b>　' + linkWords(w.explanation, false).replace(/\n/g, "<br>") + "</div>"
        : "")
      + "</div>"
      // 操作
      + '<div class="wr-card__actions">'
      + (w.options && Object.keys(w.options).length && !w.mastered
        ? '<button type="button" class="btn wr-act wr-act--go" data-act="retrain">' + icon("refresh", 14) + "重练</button>" : "")
      + '<button type="button" class="btn wr-act" data-act="del">' + icon("trash", 14) + "删除</button>"
      + '<div class="wr-menu wr-more" id="more' + w.id + '">'
      + '<button type="button" class="icon-btn wr-more__btn" data-menu-trigger aria-haspopup="menu" aria-expanded="false" aria-controls="moreList' + w.id + '" aria-label="更多操作" title="更多操作">' + MORE_ICON + "</button>"
      + '<div class="wr-menu__list wr-menu__list--end" id="moreList' + w.id + '" role="menu" aria-labelledby="more' + w.id + '" hidden>' + menu + "</div>"
      + "</div></div>"
      + '<div class="retrain-zone"></div>'
      + '<div class="reason-zone"></div>'
      + "</article>";
  }

  function bindCard(w) {
    const el = $("w" + w.id);
    if (!el) return;
    el.querySelectorAll("[data-act]").forEach((b) => {
      b.onclick = () => {
        const act = b.dataset.act;
        closeAllMenus();
        if (act === "del") delWrong(w, el);
        else if (act === "ai") aiExplain(w, el);
        else if (act === "retrain") retrain(w, el);
        else if (act === "tutorial") goTutorial(w);
        else if (act === "practice3") practiceSameCat(w);
        else if (act === "reason") reasonEditor(w, el);
      };
    });
    const ctxBtn = el.querySelector(".ctx-toggle");
    if (ctxBtn) ctxBtn.onclick = () => {
      const body = el.querySelector(".ctx-body");
      if (!body) return;
      const open = body.classList.contains("hidden");
      body.classList.toggle("hidden", !open);
      ctxBtn.setAttribute("aria-expanded", open ? "true" : "false");
      ctxBtn.classList.toggle("is-open", open);
      sfx.play("tap");
    };
  }

  /* P1-2 去补课: 错题考点 → 对应语法教程(卡片流直接开) */
  function goTutorial(w) {
    const tid = tutByCat && tutByCat[w.category];
    if (!tid) { toast("这道题的考点没有对应教程, 试试 AI 讲解", "err"); return; }
    sfx.play("tap");
    location.href = "/tutorials?open=" + tid;
  }

  /* P1-3 同考点加练: 跳练习页自动开 3 题语法短组 */
  function practiceSameCat(w) {
    sfx.play("tap");
    location.href = "/practice?tab=grammar&cat=" + encodeURIComponent(w.category)
      + "&mode=micro&auto=1&count=3";
  }

  /* P1-5 错因归因: 四键标记(词不认识/语法不会/逻辑没懂/粗心) */
  function reasonEditor(w, el) {
    const zone = el.querySelector(".reason-zone");
    if (!zone) return;
    const has = !!zone.innerHTML.trim();
    if (has) { zone.innerHTML = ""; return; }
    zone.innerHTML = '<div class="wr-reason">'
      + '<p class="wr-hint">' + icon("tag", 12) + " 这次错在哪一环？（标记后可按错因筛选，精准补漏）</p>"
      + '<div class="chips">'
      + Object.keys(REASON_META).map((r) => '<button type="button" class="chip' + (w.reason === r ? " active" : "") + '" data-rs="' + r + '" aria-pressed="' + (w.reason === r) + '">'
        + icon(REASON_META[r].ic, 12) + " " + REASON_META[r].label + "</button>").join("")
      + (w.reason ? '<button type="button" class="chip" data-rs="">清除</button>' : "")
      + "</div></div>";
    zone.querySelectorAll("[data-rs]").forEach((c) => {
      c.onclick = async () => {
        const v = c.dataset.rs;
        try {
          await apiPatch("/api/wrongs/" + w.id, { reason: v });
          w.reason = v;
          sfx.play("tap");
          renderShell();  // pill + 筛选状态一致
        } catch (e) { toast(e.message, "err"); }
      };
    });
  }

  /* ---------- 重练 ---------- */
  function retrain(w, el) {
    const zone = el.querySelector(".retrain-zone");
    const ks = optKeys(w.options);
    zone.innerHTML = '<div class="opt-list" role="radiogroup" aria-label="重练" data-rg>'
      + ks.map((k, i) => '<button type="button" class="opt" role="radio" aria-checked="false" tabindex="' + (i === 0 ? "0" : "-1") + '" data-k="' + k + '">'
        + '<span class="o-key" aria-hidden="true">' + k + "</span>"
        + '<span class="opt__t">' + linkWords(w.options[k]) + "</span>"
        + '<span class="opt__mark" aria-hidden="true"></span></button>').join("")
      + "</div>"
      + '<div class="wr-result" hidden></div>';
    const group = zone.querySelector("[data-rg]");
    const opts = Array.from(zone.querySelectorAll(".opt"));
    // 方向键只移动焦点（不替用户作答），Enter/Space 原生答题
    if (group) group.onkeydown = (e) => {
      const i = opts.indexOf(document.activeElement);
      if (i < 0) return;
      let n = -1;
      if (e.key === "ArrowDown" || e.key === "ArrowRight") n = (i + 1) % opts.length;
      else if (e.key === "ArrowUp" || e.key === "ArrowLeft") n = (i - 1 + opts.length) % opts.length;
      else if (e.key === "Home") n = 0;
      else if (e.key === "End") n = opts.length - 1;
      if (n >= 0) { e.preventDefault(); opts[n].focus(); }
    };
    opts.forEach((b) => {
      b.onclick = async () => {
        opts.forEach((x) => (x.disabled = true));
        try {
          const r = await apiPost("/api/wrongs/" + w.id + "/answer", { choice: b.dataset.k });
          b.setAttribute("aria-checked", "true");
          opts.forEach((x) => {
            const mark = x.querySelector(".opt__mark");
            if (x.dataset.k === r.correct_answer) {
              x.classList.add("correct");
              if (mark) mark.innerHTML = icon("check", 14);
            } else if (x.dataset.k === b.dataset.k && !r.correct) {
              x.classList.add("wrong");
              if (mark) mark.innerHTML = icon("x", 14);
            }
          });
          const res = zone.querySelector(".wr-result");
          let msg = "";
          if (r.correct) {
            sfx.play("correct");
            if (r.mastered) {
              msg = "连对 2 次，这题掌握了";
              toast(msg, "ok");
              burstOn(el);
              setTimeout(renderShell, 900);
            } else {
              msg = "答对 1 次，再对 1 次就掌握";
              toast(msg, "ok", 1800);
              setTimeout(renderShell, 900);
            }
          } else {
            sfx.play("wrong");
            msg = "又错了，看看解析再试";
            toast(msg, "err");
            setTimeout(renderShell, 1100);
          }
          if (res) {
            res.className = "wr-result " + (r.correct ? "wr-result--ok" : "wr-result--err");
            res.innerHTML = icon(r.correct ? "check" : "x", 15) + "<span>" + msg + "</span>";
            res.hidden = false;
          }
          VF.live.say(msg);
        } catch (e) { toast(e.message, "err"); }
      };
    });
  }

  /* ---------- AI 讲解 ---------- */
  async function aiExplain(w, el) {
    const zone = el.querySelector(".retrain-zone");
    zone.innerHTML = '<div class="wr-panel">' + icon("sparkles", 15) + " AI 正在讲这道题…</div>";
    try {
      const r = await apiPost("/api/ai/explain/wrong", {
        question: w.question, options: w.options || null,
        your_answer: w.user_answer || "", correct_answer: w.correct_answer || "",
      });
      const text = r.explain || r.explanation || r.text || r.answer || JSON.stringify(r);
      zone.innerHTML = '<div class="wr-panel wr-panel--ai">'
        + '<div class="wr-panel__t">' + icon("sparkles", 15) + "AI 讲解</div>"
        + '<div class="wr-panel__b">' + esc(text) + "</div></div>";
      VF.live.say("AI 讲解已生成");
    } catch (e) { zone.innerHTML = '<div class="wr-panel wr-panel--bad">' + esc(e.message) + "</div>"; }
  }

  /* ---------- 批量删除(勾选后一次删) ---------- */
  function bulkRefresh() {
    const n = document.querySelectorAll(".bulk-sel:checked").length;
    const c = $("bulkCnt"); if (c) c.textContent = n;
    const b = $("bulkDelBtn"); if (b) b.classList.toggle("hidden", n === 0);
    const bar = $("bulkBar"); if (bar) bar.classList.toggle("hidden", n === 0);
    if (n > 0) VF.live.say("已选 " + n + " 条");
  }
  document.addEventListener("change", (e) => {
    if (e.target && e.target.classList && e.target.classList.contains("bulk-sel")) bulkRefresh();
  });
  document.addEventListener("click", async (e) => {
    const b = e.target && e.target.closest ? e.target.closest("#bulkDelBtn") : null;
    if (!b) return;
    const ids = Array.from(document.querySelectorAll(".bulk-sel:checked")).map((x) => Number(x.value));
    if (!ids.length) return;
    const ok = await VF.dialog.confirm("删除选中的 " + ids.length + " 条错题？删除后不可恢复", "", [
      { label: "取消", value: "cancel", variant: "ghost" },
      { label: "删除", value: "ok", variant: "danger" },
    ]);
    if (ok !== "ok") return;
    try {
      await apiPost("/api/wrongs/batch-delete", { ids });
      toast("已删除 " + ids.length + " 条", "ok");
      renderShell();
    } catch (err) { toast(err.message, "err"); }
  });

  /* ---------- 删除 ---------- */
  async function delWrong(w, el) {
    try {
      await apiDel("/api/wrongs/" + w.id);
      el.classList.add("is-removing");
      setTimeout(renderShell, 260);
      toast("已删除", "");
    } catch (e) { toast(e.message, "err"); }
  }

  /* ---------- 拍照/粘贴 OCR（支持多张图片, 合并后一次预览入库） ---------- */
  async function uploadPhoto() {
    const fs = Array.from($("photoInput").files || []);
    $("photoInput").value = "";
    if (!fs.length) return;
    ocrFiles(fs);
  }
  async function ocrFile(file) { return ocrFiles([file]); }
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
  async function ocrFiles(files) {
    const list = Array.isArray(files) ? files : [files];
    if (!list.length) return;
    const btn = $("photoBtn");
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
      // 多图：逐图解析后智能合并（文章去重叠拼接 + 题目合并重编号）
      showOcrPreview({ text: pages[0].text, confidence: conf }, imgPath, unders, pages);
    } catch (e) { toast(e.message, "err"); }
    finally { if (btn && list.length > 1) btn.innerHTML = icon("camera", 15) + "拍照录入"; }
  }
  // 浙江专升本英语全题型（语法词汇小题 + 考纲整篇题型），供 AI 分类与手动选题型
const ZSB_TYPES = ["从句·名词性","从句·定语","从句·状语","虚拟语气","时态语态",
  "非谓语动词","词义辨析","固定搭配","介词连词","形容词副词","代词","情态动词",
  "主谓一致","倒装强调","情景交际","词汇拼写",
  "阅读理解·四选一","阅读理解·七选五","选词填空·十五选十","完形填空","篇章问答",
  "翻译·英译汉","翻译·汉译英","写作"];
const typeDl = () => '<datalist id="typeList">' + ZSB_TYPES.map((t) => '<option value="' + t + '">').join("") + "</datalist>";

  /* ---------- 弹层公共件（VF.dialog 原生 dialog：Esc / 焦点归还 / 滚动锁 / <768 整屏底部 sheet） ---------- */
  function fieldHTML(id, label, control, cls) {
    return '<div class="wr-field' + (cls ? " " + cls : "") + '">'
      + '<label class="f-label" for="' + id + '">' + label + "</label>" + control + "</div>";
  }
  function wireDialog(dlg) {
    dlg.classList.add("wr-dialog");
    const onBackdrop = (e) => { if (e.target === dlg) dlg.close(); };
    dlg.addEventListener("click", onBackdrop);
    dlg.addEventListener("keydown", (e) => {
      if (e.key !== "Enter" || !e.target || e.target.tagName !== "INPUT") return;
      e.preventDefault();
      const save = dlg.querySelector("#mSave");
      if (save) save.click();
    });
    dlg.addEventListener("close", () => {
      dlg.classList.remove("wr-dialog", "wr-dialog--form");
      dlg.removeEventListener("click", onBackdrop);
      document.body.classList.remove("wr-dialog-open");
    }, { once: true });
    document.body.classList.add("wr-dialog-open");
    return dlg;
  }

  function showOcrPreview(ocr, imagePath, underlines, pages) {
    underlines = underlines || [];
    const text = (ocr.text || "").trim();
    const conf = ocr.confidence || 0;
    const intro = ocr.error
      ? '<div class="wr-panel wr-panel--bad">没识别到文字（' + esc(ocr.error) + "），可手动填写或重拍</div>"
      : '<p class="wr-hint">置信度 ' + Math.round(conf * 100) + "% · 已自动拆分题干/选项"
        + (underlines.length ? " · 检测到 " + underlines.length + " 处下划线（已显示为 ____）" : "")
        + " · 题型与正确答案由题库+AI 自动判定</p>";
    const body = '<div class="wr-form">'
      + intro
      + '<div id="mMatchZone"></div>'
      + '<div id="mSingleForm">'
      + fieldHTML("mCtx", "题目原文/材料（阅读、完形等大题干，可留空）", '<textarea class="input" id="mCtx" rows="3" placeholder="粘贴阅读原文/完形短文/翻译材料等"></textarea>')
      + fieldHTML("mQ", "题干 *", '<textarea class="input" id="mQ" rows="4">' + esc(text) + "</textarea>")
      + '<div id="mOpts"></div>'
      + '<div class="wr-grid2">'
      + fieldHTML("mA", "正确答案（程序判定）", '<input class="input" id="mA" placeholder="如：B 或填词">')
      + fieldHTML("mC", "题型分类", '<input class="input" id="mC" list="typeList" placeholder="如：从句·名词性">')
      + "</div>"
      + fieldHTML("mE", "解析", '<textarea class="input" id="mE" rows="3"></textarea>')
      + '<button type="button" class="btn btn-block wr-save" id="mSave">' + icon("check", 15) + "保存到错题本</button>"
      + typeDl()
      + "</div></div>";

    const dlg = VF.dialog.open({
      title: "OCR 识别 · 拍题秒出解析（借鉴「作业帮」）",
      body: body,
      actions: [{ label: "关闭", value: "close", variant: "secondary" }],
    });
    wireDialog(dlg);
    dlg.classList.add("wr-dialog--form");

    const aiClassify = (list, done) => {
      const zone = dlg.querySelector("#mMatchZone");
      if (zone && !dlg.querySelector("#mAiZone")) {
        zone.insertAdjacentHTML("beforeend",
          '<p class="wr-hint wr-hint--ai" id="mAiZone">' + icon("sparkles", 13) + " AI 正在判定题型与正确答案…</p>");
      }
      apiPost("/api/wrongs/classify", {
        items: list.map((q) => ({ no: q.no, question: q.question, options: q.options, context: q.context || "" }))
      }).then((r) => {
        const el = dlg.querySelector("#mAiZone"); if (el) el.remove();
        if ((r.source === "local" && !(r.items || []).length) || !(r.items || []).length) {
          toast("AI 未配置或暂不可用，已用题库匹配结果", "", 3200);
          return;
        }
        done(r.items || []);
      }).catch(() => {
        const el = dlg.querySelector("#mAiZone"); if (el) el.remove();
        toast("AI 判定失败，已用题库匹配结果", "err");
      });
    };

    // 作业帮式：自动拆分题干/选项 + 匹配题库 + AI 判定题型答案
    // 多图走 parse-multi（逐图解析 + 文章去重叠拼接 + 题目合并重编号）；单图走 parse
    const parseCall = (pages && pages.length > 1)
      ? apiPost("/api/wrongs/parse-multi", { pages: pages })
      : apiPost("/api/wrongs/parse", { text: text, lines: ocr.lines || [], image_path: imagePath || "" });
    parseCall.then((pr) => {
      const applyQ = (q) => {
        if (q.question) dlg.querySelector("#mQ").value = q.question;
        const mCtx = dlg.querySelector("#mCtx");
        if (mCtx && q.context) mCtx.value = q.context;
        const opts = q.options || {};
        const keys = ["A", "B", "C", "D"];
        dlg.querySelector("#mOpts").innerHTML = '<p class="wr-hint">选项（可改）</p>'
          + '<div class="wr-grid2 wr-grid2--tight">'
          + keys.map((k) => '<div class="wr-field"><label class="f-label" for="mo' + k + '">选项 ' + k + "</label>"
            + '<input class="input" id="mo' + k + '" placeholder="选项 ' + k + '" value="' + esc(opts[k] || "") + '"></div>').join("")
          + "</div>";
        const mA = dlg.querySelector("#mA");
        const mC = dlg.querySelector("#mC");
        const mE = dlg.querySelector("#mE");
        if (q.match) {
          dlg.querySelector("#mMatchZone").innerHTML = '<div class="wr-panel wr-panel--ok">' + icon("check", 14)
            + " 已匹配题库（" + esc(q.match.source) + "）· 答案 " + esc(q.match.answer)
            + " · 题型 " + esc(q.match.category) + "</div>";
          mA.value = q.match.answer || "";
          mC.value = q.match.category || "";
          mE.value = q.match.explanation || "";
          if (!Object.keys(opts).length && q.match.options) {
            Object.keys(q.match.options).forEach((k) => { const el = dlg.querySelector("#mo" + k); if (el) el.value = q.match.options[k]; });
          }
        } else {
          dlg.querySelector("#mMatchZone").innerHTML = '<div class="wr-panel">' + icon("bulb", 14)
            + " 未匹配题库，AI 正在判定正确答案与题型…</div>";
        }
      };
      if (pr.count > 1 && pr.questions) {
        // 整面卷子：列出识别到的所有题，勾选入库（默认全选），每题可展开微调
        const sf = dlg.querySelector("#mSingleForm");
        if (sf) sf.hidden = true;
        // 共享材料：取第一道题的 context（parser 提取的阅读/完形原文）
        const sharedCtx = (pr.questions[0] && pr.questions[0].context) || "";
        const ctxWarn = pr.context_incomplete
          ? '<div class="wr-panel wr-panel--warn">' + icon("bulb", 14) + " 文章/材料开头疑似未拍全（以半句话开始），建议重拍把文章第一段拍进画面，或手动补全文。</div>"
          : "";
        const selData = pr.questions.map((q) => ({
          no: q.no,
          question: q.question || "",
          options: q.options || {},
          correct_answer: (q.match ? q.match.answer : "") || "",
          explanation: (q.match ? q.match.explanation : "") || "",
          category: (q.match ? q.match.category : "") || "",
          user_answer: (q.marked_answers && q.marked_answers[0]) || "",
          context: q.context || "",
        }));
        const selSet = new Set(selData.map((_, k) => k));   // 默认全选
        let expandIdx = -1;
        dlg.querySelector("#mMatchZone").innerHTML =
          ctxWarn
          + '<div class="wr-batchcard"><div class="wr-batchcard__head">'
          + '<span class="wr-batchcard__t">' + icon("scan", 14) + " 识别到 " + pr.count + " 道题 · 勾选要入库的</span>"
          + '<span class="wr-batchcard__acts">'
          + '<button type="button" class="btn btn-ghost btn-sm" id="mAllOn">全选</button>'
          + '<button type="button" class="btn btn-ghost btn-sm" id="mAllOff">全不选</button></span></div>'
          + fieldHTML("mSharedCtx", "题目原文/材料（阅读、完形等大题干，作用于本次所有题，可改）", '<textarea class="input" id="mSharedCtx" rows="2">' + esc(sharedCtx) + "</textarea>")
          + '<div id="mSelList" class="sel-list"></div>'
          + '<p class="wr-hint">已选 <b id="mSelCount">' + selSet.size + "</b> / " + pr.count + " 道 · 题型与正确答案由题库+AI 判定</p>"
          + '<button type="button" class="btn btn-block wr-save" id="mBatchSel">' + icon("check", 15) + " 导入选中的 " + selSet.size + " 道</button></div>";
        const listEl = dlg.querySelector("#mSelList");
        const countEl = dlg.querySelector("#mSelCount");
        const batchBtn = dlg.querySelector("#mBatchSel");
        const updateSel = () => {
          dlg.querySelectorAll(".sel-cb").forEach((cb) => { cb.checked = selSet.has(parseInt(cb.dataset.i, 10)); });
          dlg.querySelectorAll(".sel-row").forEach((row) => { row.classList.toggle("sel-on", selSet.has(parseInt(row.dataset.i, 10))); });
          countEl.textContent = selSet.size;
          batchBtn.innerHTML = icon("check", 15) + " 导入选中的 " + selSet.size + " 道";
          batchBtn.disabled = selSet.size === 0;
        };
        const renderRow = (d, k) => {
          const catPill = d.category ? ' <span class="pill blue mini">' + esc(d.category) + "</span>" : "";
          return '<div class="sel-row' + (selSet.has(k) ? " sel-on" : "") + '" data-i="' + k + '">'
            + '<div class="sel-head"><input type="checkbox" class="sel-cb" id="selCb' + k + '" data-i="' + k + '"' + (selSet.has(k) ? " checked" : "") + ' aria-label="第 ' + (k + 1) + ' 题">'
            + '<span class="sel-no">第 ' + (k + 1) + " 题</span>"
            + '<span class="sel-q">' + esc(d.question.slice(0, 56)) + "</span>"
            + catPill
            + '<button type="button" class="btn btn-ghost btn-sm sel-edit">' + icon("pencil", 12) + "编辑</button></div>"
            + '<div class="sel-edit-box" id="selEdit' + k + '"></div></div>';
        };
        const toggleEdit = (k) => {
          const box = dlg.querySelector("#selEdit" + k);
          if (expandIdx === k) { box.innerHTML = ""; expandIdx = -1; return; }
          expandIdx = k;
          const d = selData[k];
          box.innerHTML = '<div class="wr-field"><label class="f-label" for="eq' + k + '">题干</label><textarea class="input eq" id="eq' + k + '" rows="2">' + esc(d.question) + "</textarea></div>"
            + '<p class="wr-hint">选项</p><div class="wr-grid2 wr-grid2--tight">'
            + ["A", "B", "C", "D"].map((k2) => '<div class="wr-field"><label class="f-label" for="eo' + k + k2 + '">选项 ' + k2 + "</label>"
              + '<input class="input eo' + k2 + '" id="eo' + k + k2 + '" placeholder="' + k2 + '" value="' + esc(d.options[k2] || "") + '"></div>').join("")
            + "</div>"
            + '<div class="wr-grid2">'
            + fieldHTML("ea" + k, "正确答案（程序判定）", '<input class="input ea" id="ea' + k + '" value="' + esc(d.correct_answer) + '">')
            + fieldHTML("ec" + k, "题型分类", '<input class="input ec" id="ec' + k + '" list="typeList" value="' + esc(d.category) + '">')
            + "</div>"
            + fieldHTML("ee" + k, "解析", '<textarea class="input ee" id="ee' + k + '" rows="2">' + esc(d.explanation) + "</textarea>");
        };
        const renderRows = () => {
          listEl.innerHTML = selData.map((d, k) => renderRow(d, k)).join("");
          listEl.querySelectorAll(".sel-cb").forEach((cb) => {
            cb.onclick = (e) => {
              e.stopPropagation();
              const k = parseInt(cb.dataset.i, 10);
              if (cb.checked) selSet.add(k); else selSet.delete(k);
              sfx.play("tap");
              updateSel();
            };
          });
          listEl.querySelectorAll(".sel-row").forEach((row) => {
            row.querySelector(".sel-edit").onclick = (e) => {
              e.stopPropagation();
              toggleEdit(parseInt(row.dataset.i, 10));
              sfx.play("tap");
            };
          });
          updateSel();
        };
        dlg.querySelector("#mAllOn").onclick = () => { selData.forEach((_, k) => selSet.add(k)); sfx.play("tap"); renderRows(); };
        dlg.querySelector("#mAllOff").onclick = () => { selSet.clear(); sfx.play("tap"); renderRows(); };
        const readRow = (k) => {
          const d = selData[k];
          const box = dlg.querySelector("#selEdit" + k);
          if (!box || !box.innerHTML) return d;
          const g = (sel) => { const el = box.querySelector(sel); return el ? el.value.trim() : ""; };
          const opts = {};
          ["A", "B", "C", "D"].forEach((k2) => { const v = g(".eo" + k2); if (v) opts[k2] = v; });
          return { question: g(".eq") || d.question, options: Object.keys(opts).length ? opts : d.options,
                   correct_answer: g(".ea") || d.correct_answer, explanation: g(".ee"),
                   category: g(".ec"), marked: d.user_answer };
        };
        batchBtn.onclick = async () => {
          const sharedCtxVal = dlg.querySelector("#mSharedCtx") ? dlg.querySelector("#mSharedCtx").value.trim() : "";
          const batchItems = [];
          selData.forEach((_, k) => {
            if (!selSet.has(k)) return;
            const it = readRow(k);
            if (it.question && it.question.trim()) {
              batchItems.push({ question: it.question, options: it.options, correct_answer: it.correct_answer,
                           explanation: it.explanation, category: it.category, context: sharedCtxVal });
            }
          });
          if (!batchItems.length) { toast("没有可入库的题目", "err"); return; }
          batchBtn.disabled = true;
          batchBtn.innerHTML = icon("rotate", 15) + " 正在入库 " + batchItems.length + " 道…";
          try {
            const r = await apiPost("/api/wrongs/batch", { items: batchItems, image_path: imagePath });
            toast("搞定！" + r.count + " 道错题已入库（" + batchItems.filter((it) => it.correct_answer).length + " 道带程序判定答案）", "ok", 2600);
            sfx.play("complete");
            dlg.close();
            renderShell();
          } catch (e) { toast(e.message, "err"); batchBtn.disabled = false; batchBtn.innerHTML = "导入选中的 " + batchItems.length + " 道"; }
        };
        renderRows();
        // AI 自动判定：补题型 + 补正确答案（题库优先，AI 只填空缺）
        aiClassify(pr.questions, (res) => {
          let added = 0;
          selData.forEach((d, k) => {
            const r = res.find((x) => Number(x.no) === d.no) || res[k];
            if (!r) return;
            if (!d.correct_answer && r.answer) { d.correct_answer = r.answer; added++; }
            if (!d.category && r.category) d.category = r.category;
          });
          renderRows();
          toast(added ? "AI 判定完成：补出 " + added + " 道题的正确答案" : "AI 判定完成：题型已填充", "ok", 3000);
        });
      } else {
        const single = pr.questions && pr.questions[0] ? pr.questions[0] : { question: pr.question, options: pr.options, match: pr.match, marked_answers: pr.marked_answers };
        applyQ(single);
        aiClassify([{ no: single.no || 1, question: single.question || pr.question, options: single.options || pr.options }], (res) => {
          const r = res[0];
          if (!r) return;
          const mA = dlg.querySelector("#mA");
          const mC = dlg.querySelector("#mC");
          if (!mA.value && r.answer) mA.value = r.answer;
          if (!mC.value && r.category) mC.value = r.category;
          toast("AI 判定完成：" + (r.category || "未分类") + (r.answer ? " · 答案 " + r.answer : ""), "ok", 3000);
        });
      }
    }).catch(() => {});

    dlg.querySelector("#mSave").onclick = async () => {
      const q = dlg.querySelector("#mQ").value.trim();
      if (!q) { toast("题干不能为空", "err"); return; }
      const options = {};
      ["A", "B", "C", "D"].forEach((k) => { const el = dlg.querySelector("#mo" + k); if (el && el.value.trim()) options[k] = el.value.trim(); });
      try {
        await apiPost("/api/wrongs", {
          question: q,
          options: Object.keys(options).length ? options : undefined,
          correct_answer: dlg.querySelector("#mA").value.trim(),
          explanation: dlg.querySelector("#mE").value.trim(),
          category: dlg.querySelector("#mC").value.trim(),
          image_path: imagePath,
          context: dlg.querySelector("#mCtx") ? dlg.querySelector("#mCtx").value.trim() : "",
        });
        dlg.close(); toast("已存入错题本", "ok"); sfx.play("correct");
        tab = "todo"; renderShell();
      } catch (e) { toast(e.message, "err"); }
    };
  }
  document.addEventListener("paste", (e) => {
    const files = (e.clipboardData || {}).files || [];
    if (files.length && files[0].type.indexOf("image") === 0) {
      e.preventDefault();
      sfx.play("tap");
      ocrFile(files[0]);
    }
  });

  /* ---------- 手动录入 ---------- */
  function showManual() {
    const body = '<div class="wr-form">'
      + fieldHTML("mCtx", "题目原文/材料（阅读、完形等大题干，可留空）", '<textarea class="input" id="mCtx" rows="3" placeholder="粘贴阅读原文/完形短文/翻译材料等"></textarea>')
      + fieldHTML("mQ", "题干 *", '<textarea class="input" id="mQ" rows="3"></textarea>')
      + fieldHTML("mA", "正确答案", '<input class="input" id="mA" placeholder="如：B">')
      + fieldHTML("mE", "解析", '<textarea class="input" id="mE" rows="2"></textarea>')
      + fieldHTML("mC", "题型分类", '<input class="input" id="mC" list="typeList" placeholder="如：从句·名词性">')
      + '<button type="button" class="btn btn-block wr-save" id="mSave">' + icon("check", 15) + "保存</button>"
      + typeDl()
      + "</div>";
    const dlg = VF.dialog.open({
      title: "手动录入错题",
      body: body,
      actions: [{ label: "关闭", value: "close", variant: "secondary" }],
    });
    wireDialog(dlg);
    dlg.classList.add("wr-dialog--form");
    dlg.querySelector("#mSave").onclick = async () => {
      const q = dlg.querySelector("#mQ").value.trim();
      if (!q) { toast("题干不能为空", "err"); return; }
      try {
        await apiPost("/api/wrongs", {
          question: q, correct_answer: dlg.querySelector("#mA").value.trim(),
          explanation: dlg.querySelector("#mE").value.trim(),
          category: dlg.querySelector("#mC").value.trim(),
          context: dlg.querySelector("#mCtx") ? dlg.querySelector("#mCtx").value.trim() : "",
        });
        dlg.close(); toast("已录入错题本", "ok"); sfx.play("correct");
        tab = "todo"; renderShell();
      } catch (e) { toast(e.message, "err"); }
    };
  }

  renderShell();
})();

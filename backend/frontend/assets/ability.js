/* 能力工坊 — 四维能力真实数据 · 延迟保持 · 掌握分布 · 薄弱词 */
(function () {
  const app = $("app");
  if (!app) return;
  const DIMS = [
    { key: "meaning", name: "词义识别", ic: "book", cls: "blue", desc: "看词辨义 · 英译中" },
    { key: "recall", name: "主动回忆", ic: "bulb", cls: "teal", desc: "看义想词 · 提取" },
    { key: "spelling", name: "拼写输出", ic: "pencil", cls: "purple", desc: "听音/看义拼写" },
    { key: "context", name: "语境运用", ic: "compass", cls: "red", desc: "例句填空 · 语境" },
  ];
  const fmtTime = (s) => { const t = String(s || ""); return t ? t.slice(5, 16) : "—"; };

  app.innerHTML = '<div class="page-head"><h1>能力工坊</h1></div>'
    + '<div id="abRoot">' + skeletonCards(3, 120) + '</div>';

  Promise.all([
    apiGet("/api/ability/summary"),
    apiGet("/api/ability/weak?dim=meaning&limit=8").catch(() => ({ words: [] })),
  ]).then(([sum, weak0]) => {
    const ab = (sum && sum.abilities) || {};
    const mast = (sum && sum.mastery) || {};
    const del = (sum && sum.delayed) || {};
    const cards = DIMS.map((d) => {
      const a = ab[d.key] || {};
      const attempts = a.attempts || 0;
      const ok = attempts >= 20;
      const pct = Math.round((a.accuracy || 0) * 1000) / 10;
      const width = ok ? Math.max(2, Math.min(100, pct)) : 0;
      return '<article class="ab-card ws-card" data-dim="' + d.key + '">'
        + '<div class="ab-head"><span class="ab-ico ' + d.cls + '">' + icon(d.ic, 24) + '</span>'
        + '<div><h2>' + esc(d.name) + '</h2><small>' + esc(d.desc) + '</small></div></div>'
        + (ok
          ? '<div class="ab-score">' + pct + '<small>%</small><span>正确率</span></div>'
          : '<div class="ab-score na">数据积累中<small>样本 ' + attempts + ' 次</small></div>')
        + '<div class="ab-bar"><i style="width:' + width + '%;background:var(--ab-' + d.cls + ')"></i></div>'
        + '<div class="ab-meta"><span>作答 <b>' + attempts + '</b> 次</span><span>答对 <b>' + (a.correct || 0) + '</b></span><span>涉及 <b>' + (a.words || 0) + '</b> 词</span></div>'
        + '<div class="ab-reco"><button class="ws-mini-btn ghost" data-weak="' + d.key + '">查看薄弱词</button>'
        + '<a class="ws-mini-btn" href="/practice' + (d.key === "meaning" ? "?tab=grammar&cat=" + encodeURIComponent("词汇·词义辨析") : "") + '">去训练</a></div>'
        + '</article>';
    }).join("");

    const tiers = mast.tiers || {};
    const tierMax = Math.max(1, mast.total || 1);
    const tierRows = [["durable", "牢固", "#2bb89f"], ["stable", "稳定", "#66a9da"], ["fragile", "易忘", "#e77c72"], ["learning", "学习中", "#f5a632"], ["new", "未学习", "#d8bfa5"]];
    const tierHtml = tierRows.map(([k, label, col]) => {
      const n = tiers[k] || 0;
      return '<div class="ab-tier"><span class="ab-tier-l">' + label + '</span><div class="ab-tier-bar"><i style="width:' + (n / tierMax * 100) + '%;background:' + col + '"></i></div><b>' + n + '</b></div>';
    }).join("");
    const delHtml = [["24", "24 小时"], ["168", "7 天"], ["720", "30 天"]].map(([k, label]) => {
      const x = del[k] || {};
      const tested = x.tested || 0;
      const rate = x.insufficient || tested < 10 ? null : Math.round((x.rate || 0) * 1000) / 10;
      return '<div class="ab-del"><div class="ab-del-h"><b>' + label + '</b><span>' + (rate == null ? "样本积累中" : rate + "%") + '</span></div>'
        + '<div class="ab-bar"><i style="width:' + (rate == null ? 0 : Math.min(100, rate)) + '%;background:var(--ab-teal)"></i></div>'
        + '<div class="ab-del-m"><span>已测 ' + tested + ' 次</span><span>待测 ' + (x.pending || 0) + '</span></div></div>';
    }).join("");

    let weakWords = (weak0 && weak0.words) || [];
    function weakHtml() {
      if (!weakWords.length) return '<div class="fs12 faint">这个维度暂时没有薄弱词记录。</div>';
      return '<div class="ab-weak-list">' + weakWords.map((w) =>
        '<div class="ab-weak-row"><div><b>' + esc(w.word) + '</b> <span class="fs12 faint">' + esc(w.meaning || "") + '</span>'
        + '<div class="fs11 faint">作答 ' + (w.attempts || 0) + ' 次 · 正确 ' + (w.correct || 0) + ' 次 · 最近 ' + fmtTime(w.last_ts) + '</div></div>'
        + '<span class="ab-weak-pct">' + Math.round((w.accuracy || 0) * 100) + '%</span></div>').join("") + '</div>';
    }

    $("abRoot").innerHTML =
      '<section class="ab-hero ws-card">'
      + '<div class="ab-hero-txt"><div class="ws-welcome-date">真实学习数据 · 非估算</div>'
      + '<h2>四维能力面板</h2><p>基于你的实际作答记录计算；样本不足 20 次时只显示「数据积累中」，不推断分数。</p>'
      + '<div class="ab-hero-kpis"><span>已学 <b>' + (mast.learned || 0) + '</b> / ' + (mast.total || 0) + '</span>'
      + '<span>预期记忆率 <b>' + (mast.expected_recall != null ? Math.round(mast.expected_recall * 100) + "%" : "—") + '</b></span>'
      + '<span>实测记忆率 <b>' + (mast.measured_recall != null && mast.measured_tested >= 20 ? Math.round(mast.measured_recall * 100) + "%" : "数据积累中") + '</b></span></div></div>'
      + '<img class="ab-hero-art" src="/static/assets/art/illustrations/ability-workshop.png" alt="能力工坊分析台" width="949" height="949">'
      + '</section>'
      + '<section class="ab-grid" aria-label="四维能力">' + cards + '</section>'
      + '<section class="ab-two">'
      + '<article class="ws-card ab-panel"><div class="ws-card-head"><div class="ws-card-title">' + icon("clock", 17) + ' 延迟保持</div><span class="fs11 faint">间隔越久越能检验长期记忆</span></div>' + delHtml + '</article>'
      + '<article class="ws-card ab-panel"><div class="ws-card-head"><div class="ws-card-title">' + icon("award", 17) + ' 掌握分布</div><span class="fs11 faint">共 ' + (mast.total || 0) + ' 词</span></div>' + tierHtml + '</article>'
      + '</section>'
      + '<section class="ws-card ab-panel ab-weak"><div class="ws-card-head"><div class="ws-card-title">' + icon("target", 17) + ' 薄弱词清单</div>'
      + '<div class="ab-weak-tabs">' + DIMS.map((d, i) => '<button class="chip' + (i === 0 ? " active" : "") + '" data-dim="' + d.key + '">' + esc(d.name) + '</button>').join("") + '</div></div>'
      + '<div id="abWeakBody">' + weakHtml() + '</div></section>';

    $("abWeakBody").innerHTML = weakHtml();
    document.querySelectorAll(".ab-weak-tabs .chip").forEach((b) => {
      b.onclick = async () => {
        document.querySelectorAll(".ab-weak-tabs .chip").forEach((x) => x.classList.toggle("active", x === b));
        try {
          const d = await apiGet("/api/ability/weak?dim=" + encodeURIComponent(b.dataset.dim) + "&limit=8");
          weakWords = (d && d.words) || [];
        } catch (e) { weakWords = []; }
        $("abWeakBody").innerHTML = weakHtml();
      };
    });
    document.querySelectorAll("[data-weak]").forEach((b) => {
      b.onclick = () => {
        const target = document.querySelector('.ab-weak-tabs .chip[data-dim="' + b.dataset.weak + '"]');
        if (target) target.click();
        const weak = document.querySelector(".ab-weak");
        if (weak) weak.scrollIntoView({ behavior: "smooth", block: "center" });
      };
    });
  }).catch((e) => {
    $("abRoot").innerHTML = '<div class="card card-pad">能力数据加载失败：' + esc(e.message) + '</div>';
  });
})();

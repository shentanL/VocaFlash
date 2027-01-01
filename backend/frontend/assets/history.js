/* 学习记录 — 热力图 + 统计指标 + 趋势/能力/周测 + 日期明细 */
(function () {
  const app = $("app");
  if (!app) return;
  const pad2 = (n) => String(n).padStart(2, "0");
  const iso = (d) => d.getFullYear() + "-" + pad2(d.getMonth() + 1) + "-" + pad2(d.getDate());
  const parse = (s) => new Date(s + "T00:00:00");
  const addDays = (d, n) => { const x = new Date(d); x.setDate(x.getDate() + n); return x; };
  const fmtDate = (s) => { const p = String(s || "").split("-"); return p.length === 3 ? p[0] + " 年 " + parseInt(p[1], 10) + " 月 " + parseInt(p[2], 10) + " 日" : s; };
  const mmss = (sec) => Math.round((sec || 0) / 60) + " 分钟";

  app.innerHTML = '<div class="page-head"><h1>学习记录</h1></div>'
    + '<div id="histRoot">' + skeletonCards(3, 110) + '</div>'
    + '<div id="histTl" class="mt14"></div>';

  Promise.all([
    apiGet("/api/stats/overview").catch(() => ({})),
    apiGet("/api/stats/daily?days=230").catch(() => ({ days: [] })),
    apiGet("/api/stats/history_words").catch(() => ({ days: [] })),
    apiGet("/api/ability/summary").catch(() => ({})),
    apiGet("/api/weekly/history?limit=8").catch(() => ({ history: [] })),
  ]).then(([ov, daily, histWords, sum, wHist]) => {
    const days = (daily && daily.days) || [];
    const dm = {};
    days.forEach((d) => { dm[d.date] = d; });
    const today = new Date(); today.setHours(0, 0, 0, 0);
    const todayKey = iso(today);
    const todayData = dm[todayKey] || (ov && ov.today) || {};
    let activeDays = 0, totalCards = 0, totalNew = 0, totalReview = 0, totalSec = 0;
    days.forEach((d) => {
      const c = (d.new_count || 0) + (d.review_count || 0);
      if (c > 0) activeDays++;
      totalCards += c; totalNew += d.new_count || 0; totalReview += d.review_count || 0; totalSec += d.study_seconds || 0;
    });

    // ---- heatmap: 30 weeks x 7 days, real daily counts ----
    const HEAT_WEEKS = 30;
    const weekday = (today.getDay() + 6) % 7;
    const start = addDays(today, -(weekday + (HEAT_WEEKS - 1) * 7));
    const end = addDays(start, HEAT_WEEKS * 7 - 1);
    let cells = "";
    for (let i = 0; i < HEAT_WEEKS * 7; i++) {
      const d = addDays(start, i);
      const key = iso(d);
      const c = dm[key] ? (dm[key].new_count || 0) + (dm[key].review_count || 0) : 0;
      const lvl = c === 0 ? 0 : c <= 10 ? 1 : c <= 30 ? 2 : c <= 70 ? 3 : 4;
      const future = d > today;
      cells += '<span class="hist-cell' + (future ? " future" : " h" + lvl) + '" title="' + key + ' · ' + c + ' 张"></span>';
    }

    // ---- last 14 days bar chart ----
    const bars = [];
    for (let i = 13; i >= 0; i--) {
      const d = addDays(today, -i); const key = iso(d);
      const x = dm[key] || {};
      bars.push({ key, label: key.slice(5), n: (x.new_count || 0), r: (x.review_count || 0) });
    }
    const maxBar = Math.max(1, ...bars.map((b) => b.n + b.r));
    const barsHtml = bars.map((b) => {
      const h = Math.round((b.n + b.r) / maxBar * 100);
      const hn = b.n + b.r ? Math.round(b.n / (b.n + b.r) * 100) : 0;
      return '<div class="hist-bar-col" title="' + b.key + ' · 新词 ' + b.n + ' · 复习 ' + b.r + '">'
        + '<span class="hist-bar-n">' + (b.n + b.r || "") + '</span>'
        + '<div class="hist-bar" style="height:' + Math.max(2, h) + '%">'
        + (b.n + b.r ? '<i class="new" style="height:' + hn + '%"></i><i class="rev" style="height:' + (100 - hn) + '%"></i>' : "")
        + '</div><span class="hist-bar-l">' + b.label + '</span></div>';
    }).join("");

    // ---- ability summary ----
    const ab = (sum && sum.abilities) || {};
    const dims = [["meaning", "词义识别", "#66a9da"], ["recall", "主动回忆", "#39b99b"], ["spelling", "拼写输出", "#a57bd2"], ["context", "语境运用", "#e77c72"]];
    const abHtml = dims.map(([k, label, col]) => {
      const a = ab[k] || {};
      const ok = (a.attempts || 0) >= 20;
      const pct = Math.round((a.accuracy || 0) * 1000) / 10;
      return '<div class="hist-ab-row"><span class="hist-ab-l">' + label + '</span>'
        + '<div class="hist-ab-bar"><i style="width:' + (ok ? pct : 0) + '%;background:' + col + '"></i></div>'
        + '<b>' + (ok ? pct + "%" : "数据积累中") + '</b></div>';
    }).join("");

    // ---- weekly history ----
    const wh = (wHist && wHist.history) || [];
    const whHtml = wh.length ? wh.map((x) => {
      const pct = x.total_questions ? Math.round((x.score || 0) / x.total_questions * 100) : 0;
      return '<div class="hist-week-row"><span>' + esc(x.week_start) + ' ~ ' + esc(x.week_end) + '</span>'
        + '<span class="hist-week-score"><b>' + (x.score || 0) + '</b> / ' + (x.total_questions || 0) + ' <small>' + pct + '%</small></span></div>';
    }).join("") : '<div class="fs12 faint">暂无周测记录</div>';

    $("histRoot").innerHTML =
      '<section class="hist-stats">'
      + '<div class="ws-card hist-stat"><span class="hist-stat-ico blue">' + icon("calendar", 20) + '</span><div><small>累计学习天数</small><b>' + activeDays + '<em>天</em></b></div></div>'
      + '<div class="ws-card hist-stat"><span class="hist-stat-ico teal">' + icon("book", 20) + '</span><div><small>已学单词</small><b>' + ((ov && ov.learned_words) || 0) + '<em>词</em></b></div></div>'
      + '<div class="ws-card hist-stat"><span class="hist-stat-ico orange">' + icon("flame", 20) + '</span><div><small>连续打卡</small><b>' + ((ov && ov.streak_days) || 0) + '<em>天</em></b></div></div>'
      + '<div class="ws-card hist-stat"><span class="hist-stat-ico purple">' + icon("clock", 20) + '</span><div><small>今日学习</small><b>' + ((todayData.new_count || 0) + (todayData.review_count || 0)) + '<em>张</em></b></div></div>'
      + '</section>'
      + '<section class="ws-card hist-heat-card"><div class="ws-card-head"><div class="ws-card-title">' + icon("calendar", 17) + ' 学习日历</div>'
      + '<span class="fs11 faint">' + iso(start) + ' ~ ' + iso(end) + ' · 累计 ' + totalCards + ' 张</span></div>'
      + '<div class="hist-heat-wrap"><div class="hist-dow"><span>一</span><span>三</span><span>五</span><span>日</span></div>'
      + '<div class="hist-heat" aria-label="每日学习热力图">' + cells + '</div></div>'
      + '<div class="hist-legend"><span>少</span><i class="h0"></i><i class="h1"></i><i class="h2"></i><i class="h3"></i><i class="h4"></i><span>多</span>'
      + '<span class="hist-total">新词 ' + totalNew + ' · 复习 ' + totalReview + ' · 累计时长 ' + mmss(totalSec) + '</span></div></section>'
      + '<section class="hist-two">'
      + '<article class="ws-card hist-panel"><div class="ws-card-head"><div class="ws-card-title">' + icon("layers", 17) + ' 近 14 天学习量</div><div class="hist-legend-inline"><span><i class="new"></i>新词</span><span><i class="rev"></i>复习</span></div></div>'
      + '<div class="hist-bars">' + barsHtml + '</div></article>'
      + '<article class="ws-card hist-panel"><div class="ws-card-head"><div class="ws-card-title">' + icon("compass", 17) + ' 能力概览</div><a class="ws-card-more" href="/ability">能力工坊 ' + icon("chevR", 12) + '</a></div>'
      + abHtml + '<div class="hist-week-sub">周测记录</div>' + whHtml + '</article>'
      + '</section>';

    // ---- lower date timeline (existing details) ----
    const tlDays = (histWords && histWords.days) || [];
    if (!tlDays.length) {
      $("histTl").innerHTML = '<div class="ws-card card-pad fs12 faint">还没有按日期的背诵明细</div>';
      return;
    }
    let html = '<details class="hist-details ws-card"><summary>' + icon("clock", 15) + ' 按日期查看学习明细（' + tlDays.length + ' 天）</summary><div class="hist-tl-body"><div class="tl">';
    tlDays.slice().reverse().forEach((d, di) => {
      const total = d.new_count + d.review_count;
      html += '<div class="tl-day"><div class="tl-dot"></div><div class="tl-card card card-pad">'
        + '<div class="tl-head" role="button" tabindex="0" aria-expanded="false">'
        + '<div class="flex-between flex-wrap" style="gap:8px"><span class="tl-date">' + fmtDate(d.date) + '</span>'
        + '<span class="fs11 dim">背 ' + total + ' 张 · 新词 ' + d.new_count + ' · 复习 ' + d.review_count + ' · 共 ' + d.words.length + ' 词</span>'
        + '<span class="tl-toggle">▸</span></div></div>'
        + '<div class="tl-body" hidden><table class="tl-table"><thead><tr><th>单词</th><th>释义</th><th>类型</th><th>答对</th></tr></thead><tbody data-i="' + di + '"></tbody></table></div>'
        + '</div></div>';
    });
    html += '</div></div></details>';
    $("histTl").innerHTML = html;
    $("histTl").querySelectorAll(".tl-head").forEach((h) => {
      const toggle = () => {
        const body = h.nextElementSibling; if (!body) return;
        const willOpen = !!body.hidden;
        if (willOpen) {
          const tbody = body.querySelector("tbody");
          const i = tbody ? parseInt(tbody.dataset.i, 10) : -1;
          const day = tlDays.slice().reverse()[i];
          if (tbody && !tbody.childElementCount && day) {
            tbody.innerHTML = day.words.map((w) => '<tr><td class="mono">' + esc(w.word) + '</td><td>' + esc(w.meaning || "—") + '</td><td>'
              + (w.is_new ? '<span class="pill gold" style="padding:0 6px;font-size:10px">新词</span>' : '<span class="pill" style="padding:0 6px;font-size:10px">复习</span>')
              + '</td><td>' + w.correct + '/' + w.total + '</td></tr>').join("");
          }
        }
        body.hidden = !willOpen;
        h.setAttribute("aria-expanded", willOpen ? "true" : "false");
        const t = h.querySelector(".tl-toggle"); if (t) t.textContent = willOpen ? "▾" : "▸";
        h.classList.toggle("open", willOpen);
      };
      h.onclick = toggle;
      h.onkeydown = (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); toggle(); } };
    });
  }).catch((e) => {
    $("histRoot").innerHTML = '<div class="card card-pad">学习记录加载失败：' + esc(e.message) + '</div>';
  });
})();

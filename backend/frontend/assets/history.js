/* 单词背诵总览 — 路径线时间轴(端点=日期) + 每日单词表格 */
(function () {
  const app = $("app");
  if (!app) return;
  app.innerHTML = '<div class="page-head"><h1>单词背诵总览</h1></div>'
    + '<div class="fs12 dim">从第一天到今天，沿路径线回看每天背过的词</div>'
    + '<div id="tlRoot" class="mt14"></div>'
    + '<div id="tlEmpty" class="card card-pad mt14" style="display:none">还没有背诵记录，先去背一组单词吧。</div>';

  function fmtDate(s) {
    const p = String(s || "").split("-");
    if (p.length < 3) return s;
    return p[0] + " 年 " + parseInt(p[1], 10) + " 月 " + parseInt(p[2], 10) + " 日";
  }

  apiGet("/api/stats/history_words").then((r) => {
    const days = (r && r.days) || [];
    const root = $("tlRoot");
    if (!days.length) { $("tlEmpty").style.display = ""; return; }
    let html = '<div class="tl">';
    days.slice().reverse().forEach((d, di) => {
      const total = d.new_count + d.review_count;
      html += '<div class="tl-day">'
        + '<div class="tl-dot"></div>'
        + '<div class="tl-card card card-pad">'
        + '<div class="tl-head" role="button" tabindex="0" aria-expanded="false">'
        + '<div class="flex-between flex-wrap" style="gap:8px"><span class="tl-date">' + fmtDate(d.date) + '</span>'
        + '<span class="fs11 dim">背 ' + total + ' 张 · 新词 ' + d.new_count + ' · 复习 ' + d.review_count + ' · 共 ' + d.words.length + ' 词</span>'
        + '<span class="tl-toggle">▸</span></div>'
        + '</div>'
        + '<div class="tl-body" hidden>'
        + '<table class="tl-table"><thead><tr><th>单词</th><th>释义</th><th>类型</th><th>答对</th></tr></thead><tbody data-i="' + di + '"></tbody></table>'
        + '</div>'
        + '</div></div>';
    });
    html += "</div>";
    root.innerHTML = html;
    root.querySelectorAll(".tl-head").forEach((h) => {
      const toggle = () => {
        const body = h.nextElementSibling;
        if (!body) return;
        const willOpen = !!body.hidden;   // 当前隐藏 → 本次要展开
        if (willOpen) {
          const tbody = body.querySelector("tbody");
          const i = tbody ? parseInt(tbody.dataset.i, 10) : -1;
          const day = days.slice().reverse()[i];
          if (tbody && !tbody.childElementCount && day) {
            tbody.innerHTML = day.words.map((w) => '<tr><td class="mono">' + esc(w.word) + '</td><td>' + esc(w.meaning || "—") + '</td><td>'
              + (w.is_new ? '<span class="pill gold" style="padding:0 6px;font-size:10px">新词</span>'
                          : '<span class="pill" style="padding:0 6px;font-size:10px">复习</span>')
              + '</td><td>' + w.correct + '/' + w.total + '</td></tr>').join('');
          }
        }
        body.hidden = !willOpen;          // 切换显隐
        h.setAttribute("aria-expanded", willOpen ? "true" : "false");
        const t = h.querySelector(".tl-toggle");
        if (t) t.textContent = willOpen ? "▾" : "▸";
        h.classList.toggle("open", willOpen);
      };
      h.onclick = toggle;
      h.onkeydown = (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); toggle(); } };
    });
  }).catch(() => { $("tlEmpty").style.display = ""; });
})();

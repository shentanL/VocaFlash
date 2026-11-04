/* ============================================================
 * gramviz — 语法动态演示引擎(教程 dyn 卡)
 * 模板:
 *   t1 时态时间轴   t2 句子搭建(通用)  t3 从句合并
 *   t4 词序拼装     t5 动词变形链
 * 零依赖: 复用 app.js 全局 esc/icon/sfx/speak(例句点听用 speak)
 * CEO 拍板 2026-09: 教程 = 纯学习流(不承载练习), dyn 卡只做"看得懂"
 * ============================================================ */
(function () {
  function tokens(en) {
    return String(en || "").trim().split(/\s+/).map((p) => ({
      raw: p,
      norm: p.replace(/[^A-Za-z'’-]/g, "").toLowerCase(),
      display: esc(p),
    }));
  }
  function chip(word, extra) {
    return '<button type="button" class="gv-chip' + (extra || "") + '" data-w="' + esc(word.raw) + '">' + word.display + "</button>";
  }
  function clearTimers(el) { if (el.__t) { el.__t.forEach(clearInterval); el.__t.forEach(clearTimeout); el.__t = []; } }
  function later(el, fn, ms) { const id = setTimeout(fn, ms); (el.__t = el.__t || []).push(id); }

  /* ---------- 卡壳容器: 标题 + 主体 + 控制 ---------- */
  function shell(c, body) {
    return '<div class="gv-card">'
      + '<div class="gv-head"><div class="gv-title">' + icon("zap", 14) + " " + esc(c.title || "规则动起来") + "</div>"
      + (c.sub ? '<div class="gv-sub">' + esc(c.sub) + "</div>" : "") + "</div>"
      + body
      + "</div>";
  }

  function htmlT1(c) {
    const d = c.data || {};
    const axis = (d.axis || (d.states || []).map((s) => s.label)).map((a, i) =>
      '<span class="gv-tick" style="left:' + (i * 100 / Math.max(1, (d.states || []).length - 1)) + '%">' + esc(a) + "</span>").join("");
    const btns = (d.states || []).map((s, i) =>
      '<button type="button" class="gv-state" data-i="' + i + '">' + esc(s.label) + "</button>").join("");
    return shell(c, '<div class="gv gv-t1">'
      + '<div class="gv-axis"><div class="gv-cursor"></div>' + axis + "</div>"
      + '<div class="gv-stage"><div class="gv-sent"></div><div class="gv-cn"></div></div>'
      + '<div class="gv-ctrls">' + btns + "</div>"
      + (d.footnote ? '<div class="gv-note">' + esc(d.footnote) + "</div>" : "")
      + "</div>");
  }
  function initT1(el, c) {
    const d = c.data || {}; const states = d.states || [];
    if (!states.length) return;
    let cur = 0;
    const curEl = el.querySelector(".gv-cursor"), sentEl = el.querySelector(".gv-sent"),
      cnEl = el.querySelector(".gv-cn"), btns = el.querySelectorAll(".gv-state");
    function show(i, animate) {
      cur = i; const s = states[i];
      const n = Math.max(1, states.length - 1);
      curEl.style.left = (i * 100 / n) + "%";
      sentEl.innerHTML = esc(s.sentence);
      // 动词高亮 mark
      if (s.mark) {
        sentEl.innerHTML = esc(s.sentence).split(esc(s.mark)).join('<span class="gv-mark">' + esc(s.mark) + "</span>");
      }
      if (animate) { sentEl.classList.remove("gv-swap"); void sentEl.offsetWidth; sentEl.classList.add("gv-swap"); }
      cnEl.textContent = s.cn || "";
      btns.forEach((b) => b.classList.toggle("on", +b.dataset.i === i));
    }
    btns.forEach((b) => b.onclick = () => { sfx.play("tap"); show(+b.dataset.i, true); });
    show(0, true);
  }

  function htmlT2(c) {
    const d = c.data || {};
    return shell(c, '<div class="gv gv-t2">'
      + '<div class="gv-t2-words"></div>'
      + (d.cn ? '<div class="gv-cn"></div>' : "")
      + '<div class="gv-ctrls"><button type="button" class="btn btn-ghost gv-replay">' + icon("refresh", 13) + "重播</button>"
      + '<span class="fs11 dim" style="align-self:center">点词块可听发音</span></div></div>');
  }
  function initT2(el, c) {
    const d = c.data || {};
    const words = tokens(d.sentence);
    const box = el.querySelector(".gv-t2-words");
    const cn = el.querySelector(".gv-cn");
    box.innerHTML = words.map((w, i) => chip(w, ' data-gi="' + i + '"')).join("");
    const chips = box.querySelectorAll(".gv-chip");
    chips.forEach((ch) => {
      ch.onclick = () => { speak(ch.dataset.w); sfx.play("tap"); };
    });
    if (cn) cn.textContent = d.cn || "";
    const hls = new Set((d.hl || []).map((h) => h.toLowerCase().replace(/[^a-z'’-]/g, "")));
    let i = 0;
    clearTimers(el);
    el.__t = [];
    const step = () => {
      if (i >= chips.length) { after(); return; }
      const ch = chips[i];
      ch.classList.add("in");
      const n = words[i].norm;
      if (n && hls.has(n)) ch.classList.add("hl");
      i++; later(el, step, 380);
    };
    function after() {
      later(el, () => { sfx.play("correct"); }, 200);
    }
    const rep = el.querySelector(".gv-replay");
    if (rep) rep.onclick = () => { clearTimers(el); chips.forEach((x) => x.classList.remove("in", "hl")); i = 0; sfx.play("tap"); step(); };
    later(el, step, 150);
  }

  function htmlT3(c) {
    const d = c.data || {}; const fs = d.frames || [];
    const steps = fs.map((f, i) => '<button type="button" class="gv-state" data-i="' + i + '">' + esc(f.label) + "</button>").join("");
    return shell(c, '<div class="gv gv-t3">'
      + '<div class="gv-t3-stage"><div class="gv-sent big"></div><div class="gv-cn"></div></div>'
      + '<div class="gv-ctrls">' + (steps || "") + "</div>"
      + (d.footnote ? '<div class="gv-note">' + esc(d.footnote) + "</div>" : "") + "</div>");
  }
  function initT3(el, c) {
    const d = c.data || {}; const fs = d.frames || [];
    if (!fs.length) return;
    let cur = -1;
    const sent = el.querySelector(".gv-t3-stage .gv-sent"), cn = el.querySelector(".gv-t3-stage .gv-cn");
    const btns = el.querySelectorAll(".gv-state");
    function show(i) {
      cur = i; const f = fs[i];
      sent.innerHTML = esc(f.en);
      if (f.hl) {
        let h = esc(f.en);
        f.hl.forEach((x) => { h = h.split(esc(x)).join('<span class="gv-hl">' + esc(x) + "</span>"); });
        sent.innerHTML = h;
      }
      sent.classList.remove("gv-swap"); void sent.offsetWidth; sent.classList.add("gv-swap");
      cn.textContent = f.cn || "";
      btns.forEach((b) => b.classList.toggle("on", +b.dataset.i === i));
    }
    btns.forEach((b) => b.onclick = () => { sfx.play("tap"); show(+b.dataset.i); });
    later(el, () => show(0), 200);
  }

  function htmlT4(c) {
    const d = c.data || {};
    return shell(c, '<div class="gv gv-t4">'
      + '<div class="gv-t4-orig"><span class="fs11 dim">正常语序</span><div class="gv-sent"></div></div>'
      + '<div class="gv-t4-game hidden">'
      + '<div class="gv-t4-slot"></div>'
      + '<div class="gv-t4-pool"></div>'
      + '<div class="gv-t4-fb fs13"></div></div>'
      + '<div class="gv-ctrls"><button type="button" class="btn btn-primary gv-invert">' + icon("repeat", 13) + "倒装它！</button>"
      + '<button type="button" class="btn btn-ghost gv-back hidden">' + icon("rotate", 13) + "重来</button></div>"
      + '<div class="gv-note"></div></div>');
  }
  function initT4(el, c) {
    const d = c.data || {};
    const orig = el.querySelector(".gv-t4-orig .gv-sent");
    orig.innerHTML = esc(d.normal || "");
    const game = el.querySelector(".gv-t4-game"), slot = el.querySelector(".gv-t4-slot"),
      pool = el.querySelector(".gv-t4-pool"), fb = el.querySelector(".gv-t4-fb"),
      note = el.querySelector(".gv-note");
    note.textContent = d.hint || "";
    const target = tokens(d.invert || "");
    const invBtn = el.querySelector(".gv-invert"), backBtn = el.querySelector(".gv-back");
    let pi = 0; // 已拼正确数
    function begin() {
      pi = 0; fb.textContent = "";
      orig.parentElement.classList.add("dimmed");
      game.classList.remove("hidden");
      invBtn.classList.add("hidden"); backBtn.classList.remove("hidden");
      const poolToks = target.slice().sort(() => Math.random() - 0.5);
      slot.innerHTML = "";
      pool.innerHTML = poolToks.map((w, i) => chip(w, ' data-gi="' + i + '"')).join("");
      bindPool();
      later(el, () => game.scrollIntoView({ behavior: "smooth", block: "nearest" }), 60);
    }
    function bindPool() {
      pool.querySelectorAll(".gv-chip").forEach((ch) => {
        ch.onclick = () => {
          const want = target[pi];
          if (ch.dataset.w === want.raw || ch.textContent.trim() === want.raw) {
            ch.classList.add("used"); ch.disabled = true;
            const put = document.createElement("span");
            put.className = "gv-chip in ok";
            put.textContent = want.display;
            slot.appendChild(put);
            sfx.play("tap");
            pi++;
            if (pi >= target.length) {
              sfx.play("correct");
              fb.innerHTML = '<span class="ok-t">' + icon("check", 13) + " 拼对了！</span> " + esc(d.cn || "");
              if (window.burstOn) burstOn(slot);
            }
          } else {
            ch.classList.add("shake"); sfx.play("wrong");
            later(el, () => ch.classList.remove("shake"), 400);
            fb.innerHTML = '<span class="bad-t">顺序不对</span> —— 倒装后助动词/be 要跑到主语前面';
          }
        };
      });
    }
    invBtn.onclick = () => { sfx.play("tap"); begin(); };
    function renderAgain() {
      game.classList.add("hidden"); invBtn.classList.remove("hidden"); backBtn.classList.add("hidden");
      orig.parentElement.classList.remove("dimmed");
    }
    backBtn.onclick = () => { sfx.play("tap"); renderAgain(); };
  }

  function htmlT5(c) {
    const d = c.data || {};
    const forms = (d.forms || []).map((f, i) =>
      '<button type="button" class="gv-form" data-f="' + esc(f) + '" data-i="' + i + '">' + esc(f) + "</button>").join("");
    return shell(c, '<div class="gv gv-t5">'
      + '<div class="gv-t5-forms">' + forms + "</div>"
      + '<div class="gv-t5-detail"></div>'
      + '<div class="gv-ctrls"><button type="button" class="btn btn-ghost gv-play">' + icon("play", 13) + "自动轮播</button></div></div>");
  }
  function initT5(el, c) {
    const d = c.data || {}; const forms = d.forms || []; const map = d.map || {};
    if (!forms.length) return;
    const btns = el.querySelectorAll(".gv-form");
    const detail = el.querySelector(".gv-t5-detail");
    let timer = null;
    function show(i, auto) {
      btns.forEach((b) => b.classList.toggle("on", +b.dataset.i === i));
      const f = forms[i];
      detail.innerHTML = '<div class="gv-t5-f">' + esc(f) + "</div>"
        + '<div class="gv-t5-m">' + esc(map[f] || "") + "</div>";
      if (!auto) sfx.play("tap");
    }
    btns.forEach((b) => b.onclick = () => { stopAuto(); show(+b.dataset.i, false); });
    const play = el.querySelector(".gv-play");
    function stopAuto() { if (timer) { clearInterval(timer); timer = null; play.innerHTML = icon("play", 13) + "自动轮播"; } }
    play.onclick = () => {
      if (timer) { stopAuto(); return; }
      let i = 0; show(0, true);
      play.innerHTML = icon("stop", 13) + "暂停";
      timer = setInterval(() => { i = (i + 1) % forms.length; show(i, true); }, 1100);
    };
    later(el, () => show(0, false), 150);
  }

  function html(c) {
    const t = c.template || "t2";
    if (t === "t1") return htmlT1(c);
    if (t === "t3") return htmlT3(c);
    if (t === "t4") return htmlT4(c);
    if (t === "t5") return htmlT5(c);
    return htmlT2(c); // t2 与未知模板兜底
  }
  function init(el, c) {
    el.__t = [];
    const t = c.template || "t2";
    if (t === "t1") initT1(el, c);
    else if (t === "t3") initT3(el, c);
    else if (t === "t4") initT4(el, c);
    else if (t === "t5") initT5(el, c);
    else initT2(el, c);
  }
  window.Gramviz = { html: html, init: init };
})();

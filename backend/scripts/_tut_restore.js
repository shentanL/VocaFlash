/* 语法教程 — 20 篇卡片流（CEFR 分级目录 / 阅读进度条 / 例句点听 / 速览模式 / 随堂练习）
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
  let lsMode = false;   // false=语法教程, true=长难句
  let refMode = false;  // true=语法速查（Grammar Reference）
  if (new URLSearchParams(location.search).get("tab") === "ref") refMode = true;
  let band = "";                 // 目录筛选档位
  let currentTutId = 0;
  let ex = null;                 // 随堂练习会话

  function isDone(id) { return store.get("tut_done_" + id, "0") === "1"; }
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
    return '<span class="pill ' + cls + '" style="padding:2px 9px;margin-right:6px">' + esc(b) + "</span>";
  }

  /* ---------- 目录（CEFR 筛选 + 分组） ---------- */
  function renderList() {
    app.innerHTML = '<div class="page-head"><h1>语法教程</h1>'
      + '<div class="sub">浙江专升本考纲全覆盖 · 先读后练 · 少量多频，一天一篇</div></div>'
      + '<div class="chips mb14" id="lsTabs">'
      + '<button class="chip' + (!lsMode && !refMode ? " active" : "") + '" data-m="g">' + icon("book", 13) + "语法教程</button>"
      + '<button class="chip' + (lsMode ? " active" : "") + '" data-m="l">' + icon("grad", 13) + "长难句拆解</button>"
      + '<button class="chip' + (refMode ? " active" : "") + '" data-m="r">' + icon("search", 13) + "语法速查</button>"
      + "</div>"
      + (!lsMode && !refMode
        ? '<a class="card card-pad quick-card mb14" href="/pronounce" style="text-decoration:none;color:inherit">'
          + '<span class="q-ic tone-red">' + icon("mic", 19) + "</span>"
          + '<span class="q-t">发音训练 · 单词跟读 + 44 音素表</span><span class="q-s">口语教程：麦克风 5 级评分，读到 3 级算过</span></a>'
        : "")
      + '<div id="bandZone" class="mb14"></div>'
      + '<div id="listZone">' + skeletonCards(4, 76) + "</div>";
    document.querySelectorAll("#lsTabs .chip").forEach((c) => {
      c.onclick = () => { lsMode = c.dataset.m === "l"; refMode = c.dataset.m === "r"; sfx.play("tap"); renderList(); };
    });
    if (lsMode) { renderLongList(); return; }
    if (refMode) { renderRef(); return; }
    apiGet("/api/grammar/tutorials").then((d) => {
      const counts = {};
      d.tutorials.forEach((t) => { const b = bandOf(t.cefr) || "B1"; counts[b] = (counts[b] || 0) + 1; });
      let chips = "";
      CEFR_BANDS.forEach((b) => {
        const n = b.key ? (counts[b.key] || 0) : d.tutorials.length;
        chips += '<button class="chip' + (band === b.key ? " active" : "") + '" data-b="' + b.key + '">' + b.label + " · " + n + "</button>";
      });
      $("bandZone").innerHTML = '<div class="chips">' + chips + "</div>";
      document.querySelectorAll("#bandZone .chip").forEach((c) => {
        c.onclick = () => { band = c.dataset.b; sfx.play("tap"); renderList(); };
      });
      const list = d.tutorials.filter((t) => !band || bandOf(t.cefr) === band);
      const groups = {};
      list.forEach((t) => { const c = t.category || "其他"; (groups[c] = groups[c] || []).push(t); });
      const cats = Object.keys(groups).sort((a, b) => {
        const ia = CAT_ORDER.indexOf(a), ib = CAT_ORDER.indexOf(b);
        return (ia < 0 ? 99 : ia) - (ib < 0 ? 99 : ib);
      });
      const doneN = d.tutorials.filter((t) => isDone(t.id)).length;
      let html = '<div class="card card-pad mb14"><div class="flex-between">'
        + '<div class="fs13 dim">学习进度</div><div class="fs13 mono gold">' + doneN + " / " + d.tutorials.length + " 篇</div></div>"
        + '<div class="pbar gold mt8"><div style="width:' + (d.tutorials.length ? doneN / d.tutorials.length * 100 : 0) + '%"></div></div></div>';
      cats.forEach((c) => {
        html += '<div class="fs13 mono dim" style="margin:18px 0 9px">' + esc(c) + " · " + groups[c].length + " 篇</div>"
          + '<div class="grid stagger">';
        groups[c].forEach((t) => {
          const best = exBest(t.id);
          html += '<div class="card tut-item" data-id="' + t.id + '" role="button" tabindex="0">'
            + '<span class="t-num">' + (isDone(t.id) ? '<span class="ok-t">' + icon("check", 17) + "</span>" : t.id) + "</span>"
            + '<div class="grow"><div class="t-title">' + esc(t.title) + "</div>"
            + '<div class="t-meta">' + cefrPill(t.cefr)
            + "约 " + t.est_minutes + " 分钟" + (isDone(t.id) ? " · 已读完" : "")
            + (["0", "-1"].indexOf(store.get("tut_mastery_" + t.id, "x")) >= 0 ? ' <span class="pill red" style="padding:1px 7px">待复习</span>' : "")
            + (t.exercise_count ? " · 练习 " + t.exercise_count + " 题" : "")
            + (best ? ' <span class="ok-t">· 最佳 ' + best.best + "/" + best.total + "</span>" : "")
            + "</div></div>"
            + icon("chevR", 16) + "</div>";
        });
        html += "</div>";
      });
      $("listZone").innerHTML = html;
      document.querySelectorAll(".tut-item").forEach((el) => {
        el.onclick = () => openLesson(parseInt(el.dataset.id, 10));
      });
      // URL ?open=id 直达（练习页"看对应教程"）
      const want = new URLSearchParams(location.search).get("open");
      if (want) {
        openLesson(parseInt(want, 10));
        // 打开后立刻去掉 ?open，否则点"目录"返回时又会自动打开，退不出去
        history.replaceState(null, "", location.pathname);
      }
    }).catch((e) => { $("listZone").innerHTML = emptyState("alert", "加载失败", e.message); });
  }

  /* ---------- 长难句拆解（刘晓燕式：主干→从句→考点） ---------- */
  function renderLongList() {
    apiGet("/api/grammar/long-sentences").then((d) => {
      $("bandZone").innerHTML = "";
      let html = '<div class="card card-pad mb14"><div class="fs13 dim" style="line-height:1.9">刘晓燕式长难句：'
        + '不背术语，先把「主干」抓出来，再一层层加从句。句子越长，越要先找主谓。</div></div>';
      d.sentences.forEach((s) => {
        html += '<div class="card card-pad mb10 ls-card" data-id="' + s.id + '" role="button" tabindex="0">'
          + '<div class="flex-between"><span class="pill ' + (s.level === "高级" ? "red" : s.level === "中级" ? "blue" : "green") + '">' + esc(s.level) + "</span>"
          + '<span class="fs12 faint">' + s.parts.length + " 层拆解 · " + s.points.length + " 个考点</span></div>"
          + '<div class="ls-sent mt8">' + esc(s.sentence) + "</div>"
          + '<div class="ls-cn dim mt4">' + esc(s.cn) + "</div></div>";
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
        + '<div class="grow"><div class="fs12 ' + (i === 0 ? "ok-t" : "dim") + '" style="font-weight:800">' + esc(p.role) + "</div>"
        + '<div class="ls-p-en mt4">' + esc(p.en) + "</div>"
        + '<div class="ls-p-cn dim">' + esc(p.cn) + "</div>"
        + '<div class="ls-p-point">' + icon("bulb", 12) + " " + esc(p.point) + "</div></div></div>";
    });
    app.innerHTML =
      '<div class="flex-between flex-wrap mb14"><button class="btn btn-ghost" id="lsBack">' + icon("chevL", 15) + "长难句列表</button>"
      + '<span class="pill ' + (s.level === "高级" ? "red" : s.level === "中级" ? "blue" : "green") + '">' + esc(s.level) + "</span></div>"
      + '<div class="card card-pad mb14"><div class="fs12 dim" style="font-weight:800">原句（点听）</div>'
      + '<div class="ls-sent mt6" style="font-size:15.5px">' + esc(s.sentence) + "</div>"
      + '<div class="ls-cn mt4">' + esc(s.cn) + "</div>"
      + '<div class="btn-row mt10" style="margin:0"><button class="btn btn-ghost" id="lsListen">' + icon("volume", 14) + "听整句</button>"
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
  function openLesson(id) {
    currentTutId = id;
    app.innerHTML = skeletonCards(4, 90);
    apiGet("/api/grammar/tutorials/" + id + "/lesson").then((d) => {
      const rp = document.createElement("div");
      rp.className = "read-progress"; rp.id = "readProg";
      document.body.appendChild(rp);
      let body = "";
      d.cards.forEach((c, ci) => {
        if (c.type === "formula") {
          body += '<div class="tut-formula">' + icon("zap", 16) + "公式骨架"
            + '<div class="tf-main">' + esc(c.text) + "</div></div>";
        } else if (c.type === "section") {
          body += '<div class="tut-section-h"><span class="sec-num">' + esc(c.num) + "</span>" + esc(c.title) + "</div>";
        } else if (c.type === "rule") {
          body += '<div class="tut-text tut-rule' + (speedMode ? " hidden" : "") + '" data-kind="text"><span class="pill blue" style="margin-right:6px;padding:1px 8px">要点</span>' + esc(c.content) + "</div>";
        } else if (c.type === "example") {
          body += '<div class="tut-example"><div class="grow"><div class="te-en">' + hlEn(c.en, c.hl) + "</div>"
            + (c.cn ? '<div class="te-cn">' + esc(c.cn) + "</div>" : "")
            + (c.note ? '<div class="te-note">' + icon("bulb", 12) + " " + esc(c.note) + "</div>" : "") + "</div>"
            + '<button class="icon-btn listen-ex" data-t="' + esc(c.en) + '" title="听例句" style="border-color:var(--border)">'
            + icon("volume", 15) + "</button></div>";
        } else if (c.type === "pitfall") {
          body += '<div class="tut-pitfall">' + icon("alert", 15) + "坑 · " + esc(c.content) + "</div>";
        } else if (c.type === "mistake") {
          body += '<div class="tut-mistake"><div class="tm-t">常见错误</div>'
            + '<div class="tm-wrong">' + icon("x", 14) + " " + esc(c.wrong) + "</div>"
            + '<div class="tm-right">' + icon("check", 14) + " " + esc(c.right) + "</div>"
            + '<div class="tm-why">' + esc(c.why) + "</div></div>";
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
          body += '<div class="tut-coach tut-follow" data-ci="' + ci + '">'
            + '<div class="tc-head"><span class="pill green">' + icon('pencil', 12) + ' 跟做 · 立刻上手</span></div>'
            + '<div class="tc-line tc-q">' + esc(c.q) + '</div>'
            + (c.fill
              ? '<div class="flex" style="gap:8px"><input class="input" id="followInp' + ci + '" placeholder="填入答案" autocomplete="off" spellcheck="false" style="flex:1"><button class="btn btn-primary" id="followGo' + ci + '">' + icon('check', 13) + '提交</button><button class="btn btn-ghost" id="followHint' + ci + '">' + icon('bulb', 13) + '提示</button></div>'
              : '<div class="opt-list" id="followOpts' + ci + '">' + Object.keys(c.options || {}).map((k) => '<button class="opt" data-k="' + esc(k) + '"><span class="o-key">' + esc(k) + '</span><span>' + esc(c.options[k]) + '</span></button>').join('') + '</div>')
            + '<div id="followFb' + ci + '"></div></div>';
        } else if (c.type === "produce") {
          body += '<div class="tut-coach tut-produce" data-ci="' + ci + '">'
            + '<div class="tc-head"><span class="pill gold">' + icon('award', 12) + ' 回译 · 检验真会</span></div>'
            + '<div class="tc-line tc-cn">' + esc(c.cn) + '</div>'
            + '<div class="flex" style="gap:8px">'
            + '<input class="input" id="produceInp' + ci + '" placeholder="写出英文" autocomplete="off" spellcheck="false" style="flex:1">'
            + '<button class="btn btn-primary" id="produceGo' + ci + '">' + icon('check', 13) + '检查</button>'
            + '<button class="btn btn-ghost" id="produceHint' + ci + '">' + icon('bulb', 13) + '提示</button></div>'
            + '<div id="produceFb' + ci + '"></div></div>';
        } else if (c.type === "wrap") {
          body += '<div class="tut-coach tut-wrap">'
            + '<div class="tc-head"><span class="pill gold">' + icon('flag', 12) + ' 收网 · 一张图带走</span></div>'
            + '<div class="tc-summary">' + esc(c.summary) + '</div>'
            + (c.review ? '<div class="tc-review">' + icon('refresh', 12) + ' ' + esc(c.review) + '</div>' : '')
            + '<div class="tc-mastery"><span class="fs12 dim" style="font-weight:700">这节你感觉？</span>'
            + '<button class="btn btn-ghost" data-m="1">' + icon('check', 13) + '会了</button>'
            + '<button class="btn btn-ghost" data-m="0">' + icon('eye', 13) + '模糊</button>'
            + '<button class="btn btn-ghost" data-m="-1">' + icon('x', 13) + '不会</button></div></div>';
        } else {
          body += '<div class="tut-text' + (speedMode ? " hidden" : "") + '" data-kind="text">' + esc(c.content) + "</div>";
        }
      });
      app.innerHTML =
        '<div class="flex-between flex-wrap mb14">'
        + '<button class="btn btn-ghost" id="backBtn">' + icon("chevL", 15) + "目录</button>"
        + '<div class="btn-row" style="margin:0">'
        + '<button class="btn btn-ghost" id="speedBtn">' + icon("eye", 15) + (speedMode ? "看全文" : "速览模式") + "</button>"
        + '<button class="btn btn-ghost" id="aiBtn">' + icon("sparkles", 15) + "AI 讲解</button>"
        + "</div></div>"
        + '<div class="card card-pad">'
        + '<div class="mb14"><span class="pill gold">' + esc(d.category) + '</span>' + cefrPill(d.cefr)
        + '<span class="pill">' + d.stats.cards + " 张知识卡</span>"
        + ' <span class="pill">约 ' + d.est_minutes + " 分钟</span></div>"
        + '<h1 style="font-size:21px;margin-bottom:6px">' + esc(d.title) + "</h1>"
        + '<div id="aiZone"></div>'
        + "<div id='lessonBody'>" + body + "</div>"
        + '<div id="exZone" class="mt26"></div>'
        + '<div class="tac mt26"><button class="btn btn-primary btn-lg" id="doneBtn">' + icon("check", 17)
        + (isDone(d.id) ? "再读一遍，温故知新" : "读完了，打卡") + "</button></div>"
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
      document.querySelectorAll(".listen-ex").forEach((b) => {
        b.onclick = () => { speak(b.dataset.t); sfx.play("tap"); };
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
      $("doneBtn").onclick = () => {
        store.set("tut_done_" + d.id, "1");
        sfx.play("complete"); burstOn($("doneBtn"));
        toast("已打卡，这篇语法收入囊中", "ok");
        setTimeout(() => { cleanup(); renderList(); }, 800);
      };
      $("aiBtn").onclick = async () => {
        $("aiZone").innerHTML = '<div class="fb-panel mt14">' + icon("sparkles", 15) + " AI 正在梳理本节要点…</div>";
        try {
          const r = await apiPost("/api/ai/explain/grammar", { topic: d.title, context: d.category });
          const text = r.explain || r.explanation || r.text || r.answer || "";
          $("aiZone").innerHTML = '<div class="fb-panel mt14" style="border-color:var(--primary-deep)">'
            + '<div class="flex" style="font-weight:700;color:var(--primary)">' + icon("sparkles", 15) + "AI 讲解</div>"
            + '<div class="mt8" style="white-space:pre-wrap">' + esc(text) + "</div></div>";
        } catch (e) { $("aiZone").innerHTML = '<div class="fb-panel bad mt14">' + esc(e.message) + "</div>"; }
      };
      // 随堂练习：先读后练
      if (d.exercise_count > 0) {
        $("exZone").innerHTML = '<div class="tut-ex-head">' + icon("target", 17) + "随堂练习"
          + '<span class="fs12 dim" style="font-weight:700">读完就练，趁热打铁 · ' + d.exercise_count + " 题</span></div>"
          + '<div id="exBody">' + skeletonCards(2, 84) + "</div>";
        loadExercises(d.id);
      } else {
        $("exZone").innerHTML = "";
      }
      window.addEventListener("scroll", onScroll);
      window.scrollTo({ top: 0 });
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
  async function loadExercises(tutId) {
    try {
      const d = await apiGet("/api/grammar/tutorials/" + tutId + "/exercises");
      if (!d.exercises || !d.exercises.length) { $("exZone").innerHTML = ""; return; }
      ex = { list: d.exercises, qi: 0, score: 0, streak: 0, bestStreak: 0, answered: 0, done: false, link: d.link_category };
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
      + '<button class="btn btn-ghost" id="exRetry">' + icon("refresh", 15) + "再练一遍</button>"
      + (ex.link ? '<a class="btn btn-primary" href="/practice?tab=grammar&cat=' + encodeURIComponent(ex.link) + '">' + icon("target", 15) + "去练「" + esc(ex.link) + "」考点</a>" : "")
      + "</div>"
      + '<div class="fb-mnemonic mt14">' + icon("bulb", 14) + ' 少量多频：今天先到这，明天再来一篇，效果最好（British Council 理念）</div>'
      + "</div>";
    sfx.play("complete");
    $("exRetry").onclick = () => {
      ex = { list: ex.list, qi: 0, score: 0, streak: 0, bestStreak: 0, answered: 0, done: false, link: ex.link };
      sfx.play("tap"); renderExQ();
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
      + '<input id="refSearch" class="ex-input" placeholder="搜索：如 情态动词 / must / 条件句…" autocomplete="off" style="width:100%;box-sizing:border-box">'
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
            + '<div class="fs16" style="margin:10px 0 4px;font-weight:700">' + esc(it.title) + "</div>"
            + '<div class="fs13 dim" style="line-height:1.8">' + esc(it.rule) + "</div>"
            + '<div class="fs13 mt8">' + (it.examples && it.examples[0] ? esc(it.examples[0].en) : "") + "</div>"
            + '<div class="fs12 dim">' + (it.examples && it.examples[0] ? esc(it.examples[0].cn) : "") + "</div>"
            + '<div class="btn-row mt10" style="margin:10px 0 0"><button class="btn btn-ghost" id="refOpen">' + icon("book", 13) + "打开这条速查</button></div></div>";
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
      $("refList").innerHTML = '<div class="grid stagger" style="grid-template-columns:repeat(auto-fill,minmax(280px,1fr))">'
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
    return '<div class="card card-pad ref-card" data-id="' + it.id + '">'
      + '<div class="ref-head" role="button" tabindex="0"><div class="flex-between">'
      + '<span class="pill blue" style="padding:2px 8px">' + esc(it.topic) + "</span>"
      + '<span class="fs12 dim">#' + it.id + "</span></div>"
      + '<div class="fs15" style="margin:8px 0 4px;font-weight:700">' + esc(it.title) + "</div>"
      + '<div class="fs13 dim" style="line-height:1.7">' + esc(it.rule) + "</div>"
      + '<div class="fs13 mt8 ref-formula">' + esc(it.formula) + "</div>"
      + '<div class="fs12 mt8 ref-toggle" style="color:var(--faint)">' + icon("chevR", 13) + " 展开例句与易错点</div></div>"
      + '<div class="ref-body hidden-row"></div></div>';
  }
  function toggleRef(card, it) {
    const body = card.querySelector(".ref-body");
    const isOpen = card.classList.contains("open");
    document.querySelectorAll("#refList .ref-card").forEach((c) => c.classList.remove("open"));
    if (isOpen) { sfx.play("tap"); return; }
    if (!body.dataset.loaded) {
      let h = "";
      (it.examples || []).forEach((e) => {
        h += '<div class="ref-ex"><div class="grow"><div class="te-en">' + esc(e.en) + "</div>"
          + '<div class="te-cn">' + esc(e.cn) + "</div></div>"
          + '<button class="icon-btn listen-ex" data-t="' + esc(e.en) + '" title="听例句">' + icon("volume", 14) + "</button></div>";
      });
      const m = it.mistake || {};
      if (m.wrong) {
        h += '<div class="tut-mistake" style="margin-top:12px"><div class="tm-t">常见错误</div>'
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

  renderList();
})();

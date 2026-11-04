# -*- coding: utf-8 -*-
import io, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
p = r'backend/frontend/assets/practice.js'
t = open(p, encoding='utf-8').read()

# 1) 全局会话状态增加 passage/options/format
old = '''  let kind = null, sid = null, questions = [], qMap = {}, qi = 0, answered = 0, total = 0, locked = false;'''
new = '''  let kind = null, sid = null, questions = [], qMap = {}, qi = 0, answered = 0, total = 0, locked = false;
  let examFmt = "choice", examPassage = "", examOptions = [], prevNos = [];'''
assert old in t
t = t.replace(old, new)

# 2) startExam 记录 format/passage/options
old = '''      kind = "exam"; sid = d.session_id; questions = d.questions; total = d.total; qi = 0; answered = 0;
      qMap = {}; questions.forEach((q) => { qMap[q.no] = q; });
      progressSave("practice", { kind: "exam", src: source, sid: sectionId, idx: 0, total: total });
      renderQuestion(d.passage ? { passage: d.passage, title: d.title } : { title: d.title });'''
new = '''      kind = "exam"; sid = d.session_id; questions = d.questions; total = d.total; qi = 0; answered = 0;
      examFmt = d.format || "choice"; examPassage = d.passage || ""; examOptions = d.options || []; prevNos = [];
      qMap = {}; questions.forEach((q) => { qMap[q.no] = q; });
      progressSave("practice", { kind: "exam", src: source, sid: sectionId, idx: 0, total: total });
      renderQuestion(examPassage ? { passage: examPassage, title: d.title } : { title: d.title });'''
assert old in t
t = t.replace(old, new)

# 3) 增强 renderQuestion：高亮 passage 空格 + banked 选项池 + 上一题/下一题
old = '''  /* ================= 作答页（一题一屏） ================= */
  function renderQuestion(meta) {
    locked = false;
    focusMode(true);
    const q = questions[qi];
    const diff = q.difficulty || 0;
    let dots = "";
    if (kind === "grammar") {
      for (let i = 1; i <= 3; i++) dots += '<i style="width:7px;height:7px;border-radius:50%;display:inline-block;margin-left:4px;background:'
        + (i <= diff ? "var(--accent)" : "var(--panel-3)") + '"></i>';
    }
    app.innerHTML =
      '<div class="session-bar">'
      + '<button class="btn btn-ghost" id="quitBtn">' + icon("chevL", 15) + "退出</button>"
      + '<div class="pbar grow gold"><div id="pFill" style="width:' + (answered / total * 100) + '%"></div></div>'
      + '<span class="fs12 dim mono">' + (answered + 1) + " / " + total + "</span></div>"
      + '<div class="q-card">'
      + (meta && meta.passage ? '<div class="card mb14"><div class="card-title card-pad" style="padding-bottom:0;margin-bottom:6px">'
        + icon("book", 15) + "阅读原文</div><div class='q-passage'>" + esc(meta.passage) + "</div></div>" : "")
      + '<div class="card"><div class="flex-between card-pad" style="padding-bottom:0">'
      + '<span class="pill blue">' + esc(kind === "grammar" ? (q.category || "语法") : (meta && meta.title || "真题")) + "</span>"
      + (kind === "grammar" && q.is_new !== undefined ? '<span class="pill ' + (q.is_new ? "green" : "gold") + '">' + (q.is_new ? "新题" : "复习") + "</span>" : "")
      + (kind === "grammar" ? '<span class="fs12 faint">难度' + dots + "</span>" : "")
      + "</div>"
      + '<div class="q-stem">' + esc(q.question) + "</div></div>"
      + (q.hint ? '<button class="btn btn-ghost mt14" id="hintBtn">' + icon("bulb", 15) + "卡住了？看提示</button>"
        + '<div class="fb-panel hidden" id="hintPanel">' + icon("bulb", 15) + " " + esc(q.hint) + "</div>" : "")
      + '<div class="opt-list" id="optList">'
      + Object.keys(q.options || {}).map((k) =>
          '<button class="opt" data-k="' + k + '"><span class="o-key">' + k + '</span><span>' + esc(q.options[k]) + "</span></button>").join("")
      + "</div>"
      + "</div>"
      + (q.type === "c2e" || q.type === "e2c" || q.type === "writing" || !q.options || !Object.keys(q.options).length ? renderSelfCheck(q) : "")
      + '<div id="fbZone"></div>'
      + "</div>";
    $("quitBtn").onclick = () => { progressClear("practice"); renderHome(); };
    if ($("hintBtn")) $("hintBtn").onclick = () => { $("hintPanel").classList.remove("hidden"); $("hintBtn").classList.add("hidden"); sfx.play("tap"); };
    document.querySelectorAll("#optList .opt").forEach((b) => { b.onclick = () => answerQ(b.dataset.k, null); });
    if ($("revealBtn")) $("revealBtn").onclick = () => { $("revealZone").classList.remove("hidden"); $("revealBtn").classList.add("hidden"); sfx.play("tap"); };
    if ($("rateYes")) $("rateYes").onclick = () => answerQ(null, 1);
    if ($("rateNo")) $("rateNo").onclick = () => answerQ(null, 0);
    window.scrollTo({ top: 0, behavior: "smooth" });
  }'''
new = '''  /* ================= 作答页（一题一屏 · 完形整篇显示 · 选项池作答） ================= */
  function renderPassageHTML(passage, curNo) {
    if (!passage) return "";
    // 高亮空格：匹配 "21. ______"、" 26 "、" 36 " 等题号占位
    let out = esc(passage);
    out = out.replace(/(\\d{1,2})\\.\\s*_{3,}/g, (m, no) => {
      const n = parseInt(no, 10);
      return '<span class="passage-blank' + (n === curNo ? " cur" : "") + '" data-no="' + n + '">' + no + '.</span>';
    });
    out = out.replace(/([^>]|^)(\\d{1,2})(\\s)(?=[A-Za-z])/g, (m, pre, no, sp) => {
      const n = parseInt(no, 10);
      if (n < 1 || n > 99) return m;
      // 避免误伤普通数字（仅当附近有上下文题号池时高亮）——这里保守：只高亮 21-71 区间的空格
      if (n >= 21 && n <= 71 && !/[A-Za-z]/.test(pre)) {
        return pre + '<span class="passage-blank' + (n === curNo ? " cur" : "") + '" data-no="' + n + '">' + no + '</span>' + sp;
      }
      return m;
    });
    return out;
  }
  function renderQuestion(meta) {
    locked = false;
    focusMode(true);
    const q = questions[qi];
    const diff = q.difficulty || 0;
    let dots = "";
    if (kind === "grammar") {
      for (let i = 1; i <= 3; i++) dots += '<i style="width:7px;height:7px;border-radius:50%;display:inline-block;margin-left:4px;background:'
        + (i <= diff ? "var(--accent)" : "var(--panel-3)") + '"></i>';
    }
    const isBanked = kind === "exam" && examFmt === "banked";
    const isChoice = kind === "exam" && !isBanked && q.options && Object.keys(q.options).length > 0;
    // 上一题按钮
    const prevBtn = prevNos.length ? '<button class="btn btn-ghost" id="prevBtn">' + icon("chevL", 15) + "上一题</button>" : "";
    let stem = q.question || "";
    if (isBanked) stem = "第 " + q.no + " 空";
    // 选项区
    let optsHTML = "";
    if (isBanked) {
      // 选项池（七选五 A-G / 选词填空 A-O）
      const pool = examOptions.length ? examOptions : Object.keys(q.options || {}).map((k) => ({ key: k, text: q.options[k] }));
      optsHTML = '<div class="opt-pool mt16" id="optList">'
        + '<div class="fs13 dim mb8">' + icon("layers", 13) + " 选项池（点击字母作答）</div>"
        + '<div class="pool-grid">' + pool.map((o) =>
          '<button class="pool-opt" data-k="' + esc(o.key) + '"><span class="o-key">' + esc(o.key) + "</span><span>"
          + esc(o.text || "") + "</span></button>").join("") + "</div></div>";
    } else if (isChoice) {
      optsHTML = '<div class="opt-list mt16" id="optList">'
        + Object.keys(q.options).map((k) =>
          '<button class="opt" data-k="' + k + '"><span class="o-key">' + k + '</span><span>' + esc(q.options[k]) + "</span></button>").join("")
        + "</div>";
    }
    const isSelf = kind === "exam" && !isBanked && !isChoice;
    app.innerHTML =
      '<div class="session-bar">'
      + '<button class="btn btn-ghost" id="quitBtn">' + icon("chevL", 15) + "退出</button>"
      + '<div class="pbar grow gold"><div id="pFill" style="width:' + (answered / total * 100) + '%"></div></div>'
      + '<span class="fs12 dim mono">' + (answered + 1) + " / " + total + "</span></div>"
      + '<div class="q-card">'
      + (meta && meta.passage ? '<div class="card mb14"><div class="card-title card-pad" style="padding-bottom:0;margin-bottom:6px">'
        + icon("book", 15) + (isBanked ? "短文（空格处作答）" : "阅读原文") + "</div><div class='q-passage'>"
        + renderPassageHTML(meta.passage, q.no) + "</div></div>" : "")
      + '<div class="card"><div class="flex-between card-pad" style="padding-bottom:0">'
      + '<span class="pill blue">' + esc(kind === "grammar" ? (q.category || "语法") : (meta && meta.title || "真题")) + "</span>"
      + (kind === "grammar" && q.is_new !== undefined ? '<span class="pill ' + (q.is_new ? "green" : "gold") + '">' + (q.is_new ? "新题" : "复习") + "</span>" : "")
      + (kind === "grammar" ? '<span class="fs12 faint">难度' + dots + "</span>" : "")
      + "</div>"
      + '<div class="q-stem">' + esc(stem) + "</div></div>"
      + (q.hint ? '<button class="btn btn-ghost mt14" id="hintBtn">' + icon("bulb", 15) + "卡住了？看提示</button>"
        + '<div class="fb-panel hidden" id="hintPanel">' + icon("bulb", 15) + " " + esc(q.hint) + "</div>" : "")
      + optsHTML
      + "</div>"
      + (isSelf ? renderSelfCheck(q) : "")
      + '<div id="fbZone"></div>'
      + '<div class="nav-row mt10">' + prevBtn
      + '<button class="btn btn-ghost" id="quitBtn2">' + icon("x", 15) + "结束本节</button></div>'
      + "</div>";
    $("quitBtn").onclick = () => { progressClear("practice"); renderHome(); };
    if ($("quitBtn2")) $("quitBtn2").onclick = () => { progressClear("practice"); renderHome(); };
    if ($("prevBtn")) $("prevBtn").onclick = prevQ;
    if ($("hintBtn")) $("hintBtn").onclick = () => { $("hintPanel").classList.remove("hidden"); $("hintBtn").classList.add("hidden"); sfx.play("tap"); };
    document.querySelectorAll("#optList .opt, #optList .pool-opt").forEach((b) => { b.onclick = () => answerQ(b.dataset.k, null); });
    if ($("revealBtn")) $("revealBtn").onclick = () => { $("revealZone").classList.remove("hidden"); $("revealBtn").classList.add("hidden"); sfx.play("tap"); };
    if ($("rateYes")) $("rateYes").onclick = () => answerQ(null, 1);
    if ($("rateNo")) $("rateNo").onclick = () => answerQ(null, 0);
    window.scrollTo({ top: 0, behavior: "smooth" });
  }
  function prevQ() {
    if (!prevNos.length) return;
    qi = prevNos.pop();
    answered = Math.max(0, answered - 1);
    renderQuestion(examPassage ? { passage: examPassage, title: questions[qi] && questions[qi].category || "" } : {});
  }'''
assert old in t, "renderQuestion block not found"
t = t.replace(old, new)

# 4) nextQ 记录上一题
old = '''  function nextQ() { qi++; renderQuestion(); }'''
new = '''  function nextQ() { prevNos.push(qi); qi++; renderQuestion(); }'''
assert old in t
t = t.replace(old, new)

# 5) answerQ 中 banked 模式作答后反馈：正确/错误着色到 pool 按钮
old = '''      // 选项着色
      document.querySelectorAll("#optList .opt").forEach((b) => {
        b.disabled = true;
        if (b.dataset.k === r.correct_answer) b.classList.add("correct");
        else if (b.dataset.k === choice && !r.correct) b.classList.add("wrong");
      });'''
new = '''      // 选项着色
      document.querySelectorAll("#optList .opt, #optList .pool-opt").forEach((b) => {
        b.disabled = true;
        if (b.dataset.k === r.correct_answer) b.classList.add("correct");
        else if (b.dataset.k === choice && !r.correct) b.classList.add("wrong");
      });'''
assert old in t
t = t.replace(old, new)

open(p, 'w', encoding='utf-8').write(t)
print('frontend patched')

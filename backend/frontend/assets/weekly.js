/* 每周测评（2026-12）：状态/60s 服务端计时/翻译/结果/历史 */
(function () {
  const app = $("app");
  let stateData = null, assessment = null, serverOffset = 0, tick = null, busy = false;
  function stopTimer() { if (tick) { clearInterval(tick); tick = null; } }
  function serverNow() { return Date.now() / 1000 + serverOffset; }
  function fmt(sec) { sec = Math.max(0, Math.ceil(sec)); return sec + "s"; }
  function sectionName(q) {
    if (!q) return "";
    if (q.section === "vocab") return "Section A · 词汇输入";
    return q.direction === "en_to_zh" ? "Section B · 英译中" : "Section B · 中译英";
  }
  window.addEventListener("pagehide", stopTimer);
  window.addEventListener("beforeunload", stopTimer);
  async function exitWeekly() {
    stopTimer();
    assessment = null;
    refreshStatus();
  }
  async function refreshStatus() {
    stopTimer();
    assessment = null;
    document.body.classList.remove("focus");
    try { const s = await apiGet("/api/weekly/status"); renderStatus(s); }
    catch (e) { app.innerHTML = '<div class="card card-pad">加载失败：' + esc(e.message) + "</div>"; }
  }
  async function loadHistory() {
    try { const h = await apiGet("/api/weekly/history?limit=12"); return h.history || []; }
    catch (e) { return []; }
  }
  async function loadRemediation() {
    try { const d = await apiGet("/api/weekly/remediation"); return (d && d.words) || []; }
    catch (e) { return []; }
  }
  function bindStart(id) {
    const b = $("startWeekly");
    if (b) b.onclick = async () => {
      if (busy) return; busy = true; b.disabled = true;
      try {
        const d = await apiPost("/api/weekly/start", {});
        loadAssessment(d);
        busy = false;
      } catch (e) { toast(e.message || "开始失败", "wrong"); busy = false; b.disabled = false; }
    };
  }
  async function submitForce() {
    if (!assessment || busy) return;
    busy = true;
    try {
      const d = await apiPost("/api/weekly/assessment/" + assessment.assessment_id + "/submit", {});
      loadAssessment(d);
    } catch (e) { toast(e.message || "提交失败", "wrong"); }
    busy = false;
  }
  async function renderStatus(s) {
    stateData = s;
    const hist = await loadHistory();
    const rem = await loadRemediation();
    const av = s.available;
    let html = '<div class="page-head"><h1>每周测评</h1><div class="sub">周一至周日 · 周日开放 · 60 秒词汇输入 + 5 英译中 + 5 中译英 · 时区 ' + esc(s.timezone) + "</div></div>";
    if (s.locked) {
      html += '<div class="card card-pad mb14" style="border-color:rgba(232,168,56,.6)"><div class="card-title">学习已锁定 · 上周测评逾期</div>'
        + '<div class="fs13">上周（' + esc(s.previous_week.week_start) + " ~ " + esc(s.previous_week.week_end) + '）有 ' + s.previous_week.eligible_count + ' 个合格词未完成测评。完成测评后自动解锁，分数不影响解锁。</div></div>';
    }
    if (av) {
      const a = av.assessment;
      html += '<div class="card card-pad mb14"><div class="card-title">' + (av.overdue ? "逾期待补测评" : "本周测评") + " · " + esc(av.week_start) + " ~ " + esc(av.week_end) + "</div>"
        + '<div class="fs13 mb8">合格词汇：<b>' + av.eligible_count + "</b> 个 · 词汇题数 = N = " + av.eligible_count + " · 翻译固定 10 题（5 英译中 + 5 中译英）</div>"
        + (a && a.status === "completed" ? '<div class="fs13">已完成 · 得分 ' + (a.score || 0) + "/" + (a.total_questions || 0) + '</div><button class="btn btn-ghost mt10" id="viewResult">查看结果</button>'
          : (a ? '<div class="fs13">进行中：' + (a.total_questions || 0) + ' 题，已答 ' + (a.answered_count || 0) + '</div><button class="btn btn-primary mt10" id="resumeWeekly">继续测评</button>'
            : (av.eligible_count === 0 ? '<div class="fs13">本周没有合格词汇，自动按空测评完成，不锁定。</div>'
              : '<div class="fs13 dim">未开始。开始后题集快照固定，刷新/重登录可续答，计时由服务器强制执行。</div><button class="btn btn-primary mt10" id="startWeekly">开始本周测评</button>')));
      html += "</div>";
    } else {
      html += '<div class="card card-pad mb14"><div class="card-title">当前未开放</div><div class="fs13">每周测评在周日开放；本周合格词汇 ' + s.current_week_eligible + " 个。下一次开放：" + esc(s.next_available || "周日") + "</div></div>";
    }
    html += '<div class="card card-pad" id="weeklyBox"></div>';
    html += '<div class="card card-pad mt14"><div class="card-title">历史测评</div>' + (hist.length
      ? hist.map((x) => '<div class="flex-between" style="padding:6px 0;border-bottom:1px solid var(--border)"><span>' + esc(x.week_start) + " ~ " + esc(x.week_end) + "</span><span>" + x.score + "/" + x.total_questions + ' <button class="btn btn-ghost btn-sm week-hist" data-id="' + x.week_start + '">结果</button></span></div>').join("")
      : '<div class="fs12 faint">暂无历史 completed 测评。</div>') + "</div>";
    const remOpen = rem.filter((x) => x.state === "open");
    if (remOpen.length) {
      html += '<div class="card card-pad mt14"><div class="card-title">待补救词（' + remOpen.length + '）</div>'
        + '<div class="fs12 dim" style="margin-bottom:8px">周测失败词会自动进入下周；连续 2 次全对后清除。</div>'
        + remOpen.slice(0, 30).map((x) => '<div class="flex-between" style="padding:5px 0;border-bottom:1px solid var(--border)"><span><b>' + esc(x.word) + '</b> <span class="fs12 faint">' + esc(x.meaning || "") + '</span></span><span class="fs12 faint">失败 ' + (x.fail_count || 0) + ' 次</span></div>').join("")
        + (remOpen.length > 30 ? '<div class="fs12 faint mt6">仅显示前 30 个，共 ' + remOpen.length + ' 个</div>' : '')
        + '</div>';
    }
    app.innerHTML = html;
    if ($("startWeekly")) $("startWeekly").onclick = async () => {
      if (busy) return; busy = true;
      try { const d = await apiPost("/api/weekly/start", {}); loadAssessment(d); busy = false; }
      catch (e) { toast(e.message || "开始失败", "wrong"); busy = false; }
    };
    if ($("resumeWeekly")) $("resumeWeekly").onclick = async () => {
      try { const d = await apiGet("/api/weekly/assessment/" + av.assessment.id); loadAssessment(d); }
      catch (e) { toast(e.message, "wrong"); }
    };
    if ($("viewResult")) $("viewResult").onclick = async () => {
      try { const d = await apiGet("/api/weekly/assessment/" + av.assessment.id); loadAssessment(d); }
      catch (e) { toast(e.message, "wrong"); }
    };
    document.querySelectorAll(".week-hist").forEach((b) => b.onclick = () => {
      const item = hist.find((x) => x.week_start === b.dataset.id); if (item) renderReport(item.report);
    });
  }
  function loadAssessment(d) {
    stopTimer();
    if (!d || !d.current) document.body.classList.remove("focus");
    assessment = d;
    serverOffset = Date.parse(d.server_now) / 1000 - Date.now() / 1000;
    if (tick) clearInterval(tick);
    if (d.status === "completed") { renderReport(d.report); return; }
    if (d.checkpoint) { renderCheckpoint(d); return; }
    if (d.all_done) { renderSubmit(d); return; }
    renderQuestion(d);
  }
  function weeklyLetterBox(q) {
    const pat = Array.isArray(q.letter_pattern) ? q.letter_pattern : [];
    const n = pat.length;
    if (!n) return '<input class="input weekly-input" id="wAnswer" autocomplete="off" autocapitalize="off" spellcheck="false" aria-label="拼写单词">';
    const fs = n > 16 ? 15 : n > 12 ? 18 : n > 9 ? 22 : 27;
    let slots = "";
    pat.forEach((p) => {
      slots += '<span class="lb' + (p.pre ? ' pre' : '') + '">' + (p.pre ? esc(p.ch) : '') + '</span>';
    });
    return '<div class="gate-box" id="wGateBox"><div class="letter-box" data-len="' + n + '" style="--lbfs:' + fs + 'px">'
      + slots + '<input class="lb-input" id="wAnswer" maxlength="' + n + '" autocomplete="off" autocapitalize="off" spellcheck="false" aria-label="拼写单词"></div>'
      + '<div class="gate-hint">全盲拼写 · 每个字母都要输入 · Enter 检查</div></div>';
  }
  function weeklyEffective(q, raw) {
    const pat = Array.isArray(q.letter_pattern) ? q.letter_pattern : null;
    if (!pat || !pat.length) return raw;
    const blanks = pat.filter((p) => !p.pre).length;
    if (raw.length !== blanks) return raw;
    let out = "", t = 0;
    pat.forEach((p) => { out += p.pre ? p.ch : (raw[t++] || ""); });
    return out;
  }
  function bindWeeklyBox(q, onEnter) {
    const inp = $("wAnswer"); if (!inp) return;
    const pat = Array.isArray(q.letter_pattern) ? q.letter_pattern : null;
    if (!pat || !pat.length) return;
    const box = inp.closest(".letter-box");
    const slots = box ? box.querySelectorAll(".lb") : [];
    const update = () => {
      const v = inp.value;
      if (v.length >= slots.length) {
        slots.forEach((s, i) => {
          if (s.classList.contains("pre")) return;
          s.textContent = v[i] || "";
          s.classList.toggle("filled", !!v[i]);
        });
        return;
      }
      let bi = 0;
      slots.forEach((s) => {
        if (s.classList.contains("pre")) return;
        s.textContent = v[bi] || "";
        s.classList.toggle("filled", !!v[bi]);
        bi++;
      });
    };
    inp.addEventListener("input", update);
    inp.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); onEnter && onEnter(); } });
  }

  function renderQuestion(d) {
    const q = d.current;
    if (!q) { renderSubmit(d); return; }
    document.body.classList.add("focus");
    const isVocab = q.section === "vocab";
    const total = d.total_questions;
    const directionTip = isVocab ? "看中文释义，输入英文单词"
      : (q.direction === "en_to_zh" ? "英译中：写出中文词义" : "中译英：写出英文单词");
    app.innerHTML = '<div class="session-bar">'
      + '<button type="button" class="btn btn-ghost" id="backWeekly">' + icon("chevL", 15) + '退出测评</button>'
      + '<div class="pbar grow gold"><div id="wFill" style="width:' + (d.answered_count / total * 100) + '%"></div></div>'
      + '<span class="fs12 dim mono">' + (q.seq) + " / " + total + "</span></div>"
      + '<div class="fc-stage weekly-stage"><div class="weekly-card">'
      + '<div class="gate-head">'
      + '<div class="flex-between"><span class="pill blue">' + sectionName(q) + '</span>'
      + (isVocab ? '<span class="pill gold mono weekly-timer" id="wTimer">' + fmt(q.remaining_seconds == null ? 60 : q.remaining_seconds) + "</span>"
        : '<span class="pill faint">不限时</span>') + '</div>'
      + '<div class="gate-mean weekly-prompt">' + esc(q.prompt || "") + '</div>'
      + '<div class="fs12 dim mt8">' + directionTip + (isVocab ? " · 拼写必须正确 · 60 秒到自动交卷" : " · 支持多义项") + '</div>'
      + '</div>'
      + '<div class="weekly-answer">' + (isVocab ? weeklyLetterBox(q)
        : '<input class="input weekly-input" id="wAnswer" autocomplete="off" autocapitalize="off" spellcheck="false" placeholder="'
          + (q.direction === "en_to_zh" ? "输入中文词义" : "输入英文单词") + '" aria-label="' + directionTip + '">') + '</div>'
      + '<button type="button" class="btn btn-primary btn-block gate-check-btn" id="wSubmit">' + icon("check", 16) + (isVocab ? " 检查拼写" : " 提交答案") + '</button>'
      + '<div class="fs12 faint tac mt10" id="wHint">' + (isVocab ? "Enter 检查 · 计时以服务器截止时间为准" : "无时限 · Enter 提交") + '</div>'
      + '</div></div>';
    if ($("backWeekly")) $("backWeekly").onclick = exitWeekly;
    const inp = $("wAnswer");
    const send = () => {
      try { submitAnswer(q.id, weeklyEffective(q, inp ? inp.value : "")); }
      catch (err) { toast(err && err.message || "提交失败，请重试", "wrong"); }
    };
    if (inp) { inp.focus(); }
    if (isVocab) bindWeeklyBox(q, send);
    else if (inp) inp.onkeydown = (e) => { if (e.key === "Enter") { e.preventDefault(); send(); } };
    if ($("wSubmit")) $("wSubmit").onclick = send;
    if (isVocab) {
      const upd = () => {
        if (!q.deadline_ts || !$("wTimer")) return;
        const left = q.deadline_ts - serverNow();
        $("wTimer").textContent = fmt(Math.min(60, left));
        if (left <= 0) { stopTimer(); toast("时间到，自动提交未作答", "gold"); refreshState(); }
      };
      tick = setInterval(upd, 250); upd();
    }
  }
  async function refreshState() {
    if (!assessment) return;
    try { const d = await apiGet("/api/weekly/assessment/" + assessment.assessment_id); loadAssessment(d); }
    catch (e) { toast(e.message || "同步失败", "wrong"); }
  }
  async function submitAnswer(qid, val) {
    if (!assessment || busy) return;
    busy = true;
    const b = $("wSubmit"); if (b) { b.disabled = true; b.textContent = "提交中…"; }
    try {
      const r = await apiPost("/api/weekly/assessment/" + assessment.assessment_id + "/answer",
        { question_id: qid, response: val || "" });
      if (tick) { clearInterval(tick); tick = null; }
      if (r.timed_out) toast("已超时，本题按未作答处理", "gold");
      else if (r.correct) toast("答对了", "ok");
      else toast(r.feedback || "答错了", "");
      loadAssessment(r.state);
    } catch (e) { toast(e.message || "提交失败，可重试", "wrong"); if (b) b.disabled = false; }
    busy = false;
  }
  function renderCheckpoint(d) {
    stopTimer();
    document.body.classList.remove("focus");
    app.innerHTML = '<div class="card card-pad"><div class="card-title">阶段性休息点</div>'
      + '<div class="fs13 mb12">已完成 ' + d.answered_count + ' / ' + d.total_questions
      + ' 题。接下来不会计时，准备好再继续。</div>'
      + '<button type="button" class="btn btn-primary" id="wContinue">继续答题</button></div>';
    if ($("wContinue")) $("wContinue").onclick = async () => {
      try {
        const r = await apiPost("/api/weekly/assessment/" + d.assessment_id + "/continue", {});
        loadAssessment(r);
      } catch (e) { toast(e.message || "继续失败", "wrong"); }
    };
  }
  function renderSubmit(d) {
    stopTimer();
    document.body.classList.remove("focus");
    app.innerHTML = '<div class="card card-pad"><div class="card-title">全部题目已完成</div>'
      + '<div class="fs13 mb12">共 ' + d.total_questions + " 题，已答 " + d.answered_count + " 题。确认提交后生成本周报告并解锁正常学习。</div>"
      + '<button class="btn btn-primary" id="wFinalSubmit">确认提交</button></div>';
    if ($("wFinalSubmit")) $("wFinalSubmit").onclick = submitForce;
  }
  function renderReport(r) {
    stopTimer();
    document.body.classList.remove("focus");
    if (!r) { app.innerHTML = '<div class="card card-pad">暂无报告</div>'; return; }
    const weak = r.weak_vocabulary || [];
    const weakTotal = r.weak_vocabulary_total != null ? r.weak_vocabulary_total : weak.length;
    app.innerHTML = '<div class="page-head"><h1>测评报告</h1><div class="sub">' + esc(r.week_start || "") + " ~ " + esc(r.week_end || "") + '</div></div>'
      + '<div class="card card-pad mb14"><div class="fs12 dim">得分</div><div style="font-size:34px;font-weight:700">'
      + (r.score_pct != null ? (r.score_pct + "%") : ((r.score || 0) + " / " + (r.total_questions || 0))) + "</div>"
      + (r.words_total != null ? '<div class="fs13 mt6">词级通过 ' + (r.words_correct || 0) + " / " + r.words_total + " 词（每题等权，奇数补题 0.5 权）</div>" : '')
      + '<div class="fs13 mt8">正确 ' + (r.correct || 0) + " · 错误 " + (r.incorrect || 0) + " · 超时 " + (r.timed_out || 0) + " · 准确率 " + (r.accuracy == null ? "—" : Math.round(r.accuracy * 100) + "%") + "</div>"
      + '<div class="fs13">词汇输入 ' + (r.sections && r.sections.vocab ? r.sections.vocab.correct + "/" + r.sections.vocab.total : "—") + " · 英译中 " + (r.sections && r.sections.en_to_zh ? r.sections.en_to_zh.correct + "/" + r.sections.en_to_zh.total : "—") + " · 中译英 " + (r.sections && r.sections.zh_to_en ? r.sections.zh_to_en.correct + "/" + r.sections.zh_to_en.total : "—") + "</div>"
      + '<div class="fs12 faint mt6">拼写错误 ' + (r.spelling_mistakes || 0) + " · 词义混淆 " + (r.meaning_confusion || 0) + "</div></div>"
      + '<div class="card card-pad mb14"><div class="card-title">未通过单词（' + weakTotal + '）</div>'
      + '<div class="fs12 faint" style="margin-bottom:6px">本次测评词级未通过的全部单词，按优先级排序（P0 最优先）</div>'
      + (weak.length
        ? weak.map((w) => '<div class="flex-between" style="padding:7px 0;border-bottom:1px solid var(--border);gap:10px;align-items:flex-start"><span style="min-width:0"><b>' + esc(w.word) + '</b>'
          + (w.meaning ? ' <span class="fs12 faint">' + esc(w.meaning) + '</span>' : '')
          + (w.feedback || w.response ? '<div class="fs12 faint">' + esc(w.feedback || "") + (w.response ? ' · 你的答案：' + esc(w.response) : '') + '</div>' : "")
          + '</span><span class="pill faint mini">' + esc(w.priority || "") + "</span></div>").join("")
        : '<div class="fs12 faint">本次没有未通过单词。</div>') + "</div>"
      + '<button type="button" class="btn btn-ghost" id="backWeekly">返回每周测评</button>';
    if ($("backWeekly")) $("backWeekly").onclick = refreshStatus;
  }
  refreshStatus();
})();

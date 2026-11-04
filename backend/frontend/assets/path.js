/* 从46到146 · 智能学习路径（ADHD 对症：一次只给一个任务、看得见的进度、立即反馈） */
const Path = (function () {
  const KEY = "vf_path_v2";
  const QUESTS_PER_STAGE = 3;

  function defaults() {
    return { diagnostic_done: false, stage_id: 1, quests_in_stage: 0,
             score_est: 46, total_quests: 0, last_quest_date: "" };
  }
  function get() {
    try { const s = JSON.parse(localStorage.getItem(KEY) || "null"); return s ? Object.assign(defaults(), s) : defaults(); }
    catch (e) { return defaults(); }
  }
  function save(s) { try { localStorage.setItem(KEY, JSON.stringify(s)); } catch (e) {} }
  function reset() { save(defaults()); }

  // 阶段配置（后端为准，前端缓存）
  let _stages = null;
  async function stages() {
    if (_stages) return _stages;
    try {
      const d = await apiGet("/api/path/stages");
      _stages = d.stages;
    } catch (e) { _stages = null; }
    return _stages || [];
  }
  function stageById(sts, id) { return sts.find((s) => s.id === id) || sts[0]; }

  // 诊断：弹窗 10 题 -> 定位起始阶段
  async function runDiagnostic(onDone) {
    let qs;
    try { qs = (await apiGet("/api/path/diagnostic")).questions; }
    catch (e) { toast("诊断加载失败：" + e.message, "err"); return; }
    const mask = document.createElement("div");
    mask.className = "modal-mask";
    mask.innerHTML = '<div class="modal" style="max-width:640px"><div class="flex-between mb14">'
      + '<b>' + icon("compass", 16) + " 起点诊断 · 10 题定位你的水平</b>"
      + '<button class="icon-btn" id="dClose">' + icon("x", 16) + "</button></div>"
      + '<div class="dim fs13 mb14">答不对也没关系，这 10 题只是为了帮你找到最省力的起点。不会的题随便猜，继续往下走。</div>'
      + '<div id="dBody"></div>'
      + '<button class="btn btn-primary btn-block mt14" id="dSubmit" disabled>' + icon("flag", 15) + "看看我从哪开始</button></div>";
    document.body.appendChild(mask);
    mask.onclick = (e) => { if (e.target === mask) mask.remove(); };
    mask.querySelector("#dClose").onclick = () => mask.remove();
    const body = mask.querySelector("#dBody");
    const answers = {};
    let idx = 0;
    function renderQ() {
      const q = qs[idx];
      let html = '<div class="card"><div class="pill blue">' + esc(q.category) + " · 第 " + (idx + 1) + " / 10 题</div>"
        + '<div class="q-stem mt8">' + esc(q.question) + "</div>"
        + '<div class="opt-list mt8" style="max-height:300px;overflow:auto">'
        + Object.keys(q.options).map((k) =>
            '<button class="opt' + (answers[q.no] === k ? " correct" : "") + '" data-k="' + k + '">'
            + '<span class="o-key">' + k + '</span><span>' + esc(q.options[k]) + "</span></button>").join("")
        + "</div></div>"
        + '<div class="btn-row mt14">'
        + (idx > 0 ? '<button class="btn btn-ghost" id="dPrev">上一题</button>' : "")
        + '<button class="btn btn-primary" id="dNext" style="margin-left:auto">'
        + (idx < qs.length - 1 ? "下一题" : "完成") + ' ' + icon("arrowR", 14) + "</button></div>";
      body.innerHTML = html;
      body.querySelectorAll(".opt").forEach((b) => {
        b.onclick = () => {
          answers[q.no] = b.dataset.k;
          body.querySelectorAll(".opt").forEach((x) => x.classList.toggle("correct", x === b));
          // 严谨：答完所有题才解锁「看看我从哪开始」
          const doneAll = qs.every((q) => answers[q.no]);
          $("dSubmit").disabled = !doneAll;
          sfx.play("tap");
        };
      });
      if ($("dPrev")) $("dPrev").onclick = () => { idx--; renderQ(); };
      $("dNext").onclick = () => {
        if (idx < qs.length - 1) { idx++; renderQ(); }
        else {
          const doneAll = qs.every((q) => answers[q.no]);
          $("dSubmit").disabled = !doneAll;
          submit();
        }
      };
    }
    async function submit() {
      const missing = qs.filter((q) => !answers[q.no]);
      if (missing.length) { toast("还有 " + missing.length + " 题没选，随便选一个也能继续", "gold"); return; }
      $("dSubmit").disabled = true;
      $("dSubmit").textContent = "正在定位…";
      try {
        const r = await apiPost("/api/path/diagnostic/result", { answers });
        const st = get();
        st.diagnostic_done = true;
        st.stage_id = r.stage.id;
        st.quests_in_stage = 0;
        st.score_est = r.stage.score_from;
        save(st);
        mask.remove();
        sfx.play("levelup");
        toast(r.message, "gold", 6000);
        onDone && onDone();
      } catch (e) { toast(e.message, "err"); $("dSubmit").disabled = false; }
    }
    renderQ();
    $("dSubmit").onclick = submit;
  }

  // 完成今日任务（打卡）—— 数据驱动校验：真实达标才允许打卡。
  // 返回结构化结果供前端弹窗（不刷新页面）：
  //   {ok:true, type:"levelup"|"success"|"top", title, desc, stage_id, quests_in_stage, score_est}
  //   {ok:false, type:"done_today"|"not_met"|"fail", title, desc}
  async function completeQuest(stagesList) {
    const st = get();
    const today = new Date().toISOString().slice(0, 10);
    if (st.last_quest_date === today) {
      return { ok: false, type: "done_today", title: "今天已打过卡", desc: "明天再来，今天已经稳稳推进了一步。" };
    }
    try {
      const status = await apiGet("/api/path/status");
      const goal = (status.stages || []).find((s) => s.id === st.stage_id);
      if (goal && !goal.done) {
        return { ok: false, type: "not_met",
                 title: "还没达标，不能打卡",
                 desc: "还差 " + Math.max(0, goal.need - goal.cur) + " " + (goal.unit || "") + "。先去完成真实任务，回来就能打卡。" };
      }
    } catch (e) {
      return { ok: false, type: "fail", title: "校验失败", desc: e.message };
    }
    st.last_quest_date = today;
    st.total_quests += 1;
    st.quests_in_stage += 1;
    if (st.quests_in_stage >= QUESTS_PER_STAGE) {
      const next = stagesList.find((s) => s.id === st.stage_id + 1);
      if (next) {
        st.stage_id = next.id;
        st.quests_in_stage = 0;
        st.score_est = next.score_from;
        save(st);
        sfx.play("levelup");
        return { ok: true, type: "levelup",
                 title: "升段成功！进入「" + next.title + "」",
                 desc: "预计水平 " + next.score_from + " 分。新关卡任务已就位，继续冲。",
                 stage_id: next.id, quests_in_stage: 0, score_est: next.score_from };
      } else {
        save(st);
        sfx.play("levelup");
        return { ok: true, type: "top", title: "你已经到顶啦", desc: "8 关全部打通，保持手感，冲刺 146！" };
      }
    } else {
      save(st);
      sfx.play("correct");
      return { ok: true, type: "success",
               title: "打卡成功 +1",
               desc: "本关进度 " + st.quests_in_stage + " / " + QUESTS_PER_STAGE + "，再完成 " + (QUESTS_PER_STAGE - st.quests_in_stage) + " 次进下一阶段。",
               stage_id: st.stage_id, quests_in_stage: st.quests_in_stage, score_est: st.score_est };
    }
  }

  // 路径可视化（Duolingo 风格节点链）
  function pathHTML(stagesList, state) {
    let nodes = "";
    stagesList.forEach((s, i) => {
      const isCur = s.id === state.stage_id;
      const isDone = s.id < state.stage_id;
      const locked = s.id > state.stage_id;
      let badge;
      if (isDone) badge = '<span class="path-badge done">' + icon("check", 12) + "</span>";
      else if (isCur) badge = '<span class="path-badge cur">' + (s.score_from) + "</span>";
      else badge = '<span class="path-badge lock">' + icon("lock", 11) + "</span>";
      nodes += '<div class="path-node' + (isCur ? " cur" : "") + (isDone ? " done" : "") + (locked ? " locked" : "") + '">'
        + '<div class="path-dot">' + badge + "</div>"
        + '<div class="path-name">' + esc(s.title) + "</div>"
        + '<div class="path-score">' + s.score_from + "→" + s.score_to + "分</div></div>";
      if (i < stagesList.length - 1) nodes += '<div class="path-link' + (isDone ? " done" : "") + '"></div>';
    });
    return nodes;
  }

  return { get, save, reset, stages, stageById, runDiagnostic, completeQuest, pathHTML, QUESTS_PER_STAGE };
})();

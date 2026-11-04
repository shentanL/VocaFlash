# -*- coding: utf-8 -*-
p = r'backend/frontend/assets/index.js'
t = open(p, encoding='utf-8').read()

# ============ 替换 renderAll 主体（从 const dueN 到结尾的 app.innerHTML） ============
start = t.find("    const dueN = ddeck ? ddeck.due : 0")
end = t.find("    // deck chips 切换")
assert start > 0 and end > start, "renderAll bounds not found"

new_render = '''    const dueN = ddeck ? ddeck.due : 0, newN = ddeck ? ddeck.new : 0;
    const pathState = Path.get();
    const diagDone = pathState.diagnostic_done;
    const stagesList = (stages && stages.stages) || [];
    const curStage = diagDone && stagesList.length ? Path.stageById(stagesList, pathState.stage_id) : null;

    // 单词补给数字：与 scheduler 一致（复习封顶 10、标准新词 5）
    const revN = Math.min(dueN, 10), newWordN = Math.min(newN, 5);
    const hasWords = revN > 0 || newWordN > 0;
    const wordMin = Math.max(1, Math.round((revN + newWordN) * 0.35));

    app.innerHTML =
      '<div class="page-head"><h1>' + greet + '</h1>'
      + '<div class="sub">' + new Date().toLocaleDateString("zh-CN", { month: "long", day: "numeric", weekday: "long" })
      + " · 当前词库：" + esc(DECK_NAMES[dk] || "") + "</div></div>"

      + renderCdBanner(cd)

      + (progressLoad("study") ? '<div class="resume-bar card mb14"><span class="q-ic tone-blue">' + icon("rotate", 17) + "</span>"
        + '<span class="grow rb-t">上次背单词学到一半，继续把剩下的啃完？</span>'
        + '<a class="btn btn-blue" href="/study">' + icon("play", 14) + "继续</a></div>" : "")

      // ===== 主任务卡：永远只有一个主任务，且 = 通关路径当前关卡 =====
      + renderMainCard(diagDone, curStage, stagesList, pathState)

      // ===== 单词补给卡（主任务之外的可选补给，弱化显示） =====
      + renderWordCard(hasWords, revN, newWordN, wordMin, dk, chips, diagDone)

    ;

    // deck chips 切换 → 只改单词补给卡数字与链接（不影响主任务）
    document.querySelectorAll("#deckChips .chip").forEach((c) => {
      c.onclick = () => {
        document.querySelectorAll("#deckChips .chip").forEach((x) => x.classList.remove("active"));
        c.classList.add("active");
        const k = c.dataset.deck;
        store.set("deck", k);
        const d = due.decks.find((x) => x.key === k);
        const r1 = document.querySelector("#stepRev");
        const r2 = document.querySelector("#stepNew");
        if (r1) r1.textContent = Math.min(d.due, 10);
        if (r2) r2.textContent = Math.min(d.new, 5);
        const cm = $("ctaMicro"); if (cm) cm.href = "/study?deck=" + k + "&mode=micro";
        const ws = $("ctaWords"); if (ws) ws.href = "/study?deck=" + k;
        sfx.play("tap");
      };
    });
'''
t = t[:start] + new_render + t[end:]

# ============ 新增 renderMainCard / renderWordCard 函数，替换旧 renderPathSection ============
old_path_start = t.find("  function renderPathSection(stages) {")
old_path_end = t.find("  function quickCard(ic, tone, t, sub, href) {")
assert old_path_start > 0 and old_path_end > old_path_start

new_functions = '''  /* ===== 主任务卡：未诊断=测起点；已诊断=第N关今日任务 ===== */
  function renderMainCard(diagDone, curStage, stagesList, pathState) {
    if (!diagDone || !curStage) {
      // 未诊断：唯一主任务 = 测起点。欢迎语并入，不再单独弹欢迎卡
      const welcomed = store.get("coach_intro");
      return '<section class="card hero path-hero">'
        + '<div class="card-title" style="margin:0">' + icon("compass", 18) + "从 46 分到 146 分 · 你的通关路径</div>"
        + (welcomed ? "" : '<div class="fb-panel mt10" style="background:rgba(88,204,2,.07);border-color:var(--ok-edge)">'
          + icon("heart", 14) + " 这儿没有老师骂你。8 个阶段，一次只做一件事；错了只进本子不挨骂，错了才长分。</div>')
        + '<div class="dim fs13 mt8">先花 3 分钟做 10 题起点诊断，我按你的真实水平排好队——诊断完，首页只给你一个任务，照着做就行。</div>'
        + '<div class="path-chain mt14">' + Path.pathHTML(stagesList, pathState) + "</div>"
        + '<button class="btn btn-primary btn-lg btn-block mt14" id="diagBtn">' + icon("flag", 16) + "测一下我的起点（10 题 · 约 3 分钟）</button>"
        + (welcomed ? "" : '<button class="btn btn-ghost btn-block mt8" id="welcomeSkip">' + icon("eye", 14) + "先逛逛，不测</button>')
        + '</section>';
    }
    const progress = pathState.quests_in_stage;
    const dots = [];
    for (let i = 0; i < Path.QUESTS_PER_STAGE; i++) {
      dots.push('<i class="q-dot' + (i < progress ? " on" : "") + '"></i>');
    }
    return '<section class="card hero path-hero">'
      + '<div class="flex-between flex-wrap"><div class="card-title" style="margin:0">' + icon("compass", 18)
      + ' 第 ' + curStage.id + ' 关 · ' + esc(curStage.title)
      + ' <span class="pill gold">预计 ' + curStage.score_from + ' → ' + curStage.score_to + ' 分</span></div>'
      + '<span class="fs12 dim">已打卡 ' + pathState.total_quests + " 次 · 本关进度 " + progress + " / " + Path.QUESTS_PER_STAGE + "</span></div>"
      + '<div class="fb-panel mt10" style="background:rgba(232,168,56,.08)">' + icon("bulb", 14) + " 为什么做这个：" + esc(curStage.why) + "</div>"
      + '<div class="quest-box mt12"><div class="q-ic tone-gold">' + icon("target", 18) + '</div>'
      + '<div class="grow"><div class="fs14" style="font-weight:800">今日唯一任务</div>'
      + '<div class="dim fs13">' + esc(curStage.quest) + "</div></div></div>"
      + '<div class="flex-between mt12" style="align-items:center"><div class="q-dots">' + dots.join("") + "</div>"
      + '<div class="btn-row" style="margin:0">'
      + '<a class="btn btn-primary" id="startStage" href="' + esc(curStage.href || "/practice?tab=exam") + '">' + icon("play", 15) + "开始今日任务</a>'
      + '<button class="btn btn-ghost" id="questDone">' + icon("check", 15) + "我完成啦</button>'
      + "</div></div>"
      + '<div class="path-chain mt14">' + Path.pathHTML(stagesList, pathState) + "</div>"
      + '</section>';
  }

  /* ===== 单词补给卡：主任务之外的可选补给 ===== */
  function renderWordCard(hasWords, revN, newWordN, wordMin, dk, chips, diagDone) {
    const label = diagDone ? "单词补给 · 可选" : "背单词 · 可选";
    const note = diagDone
      ? "通关任务优先。单词是每天的稳定补给：先复习到期的，再学新词，保持手感。"
      : "先做上面的起点诊断；想先热热身，也可以顺手背几个词。";
    return '<section class="card card-pad mt14 word-supply">'
      + '<div class="flex-between flex-wrap" style="gap:8px">'
      + '<div class="card-title" style="margin:0">' + icon("layers", 16) + label
      + (hasWords ? ' <span class="pill blue">复习 ' + revN + " · 新 " + newWordN + "</span>" : ' <span class="pill">今日无待办</span>')
      + '</div>'
      + (chips ? '<div class="chips" id="deckChips">' + chips + "</div>" : "")
      + "</div>"
      + (hasWords
        ? '<div class="flex-between flex-wrap mt12" style="align-items:center;gap:10px">'
          + '<div class="fs13 dim">' + note + "</div>"
          + '<div class="btn-row" style="margin:0">'
          + '<a class="btn btn-blue" id="ctaWords" href="/study?deck=' + dk + '">' + icon("play", 14) + "开始 · 约 " + wordMin + " 分钟</a>"
          + '<a class="fs12" id="ctaMicro" href="/study?deck=' + dk + '&mode=micro" style="color:var(--dim);text-decoration:none;white-space:nowrap">' + icon("zap", 12) + " 2 分钟闪电学</a>'
          + "</div></div>"
        : '<div class="fs12 dim mt10">' + note + "</div>")
      + '</section>';
  }

'''
t = t[:old_path_start] + new_functions + t[old_path_end:]

# ============ 移除底部重复提示文案 ============
old_footer = '''
      + '<div class="fs12 dim mt14 tac">每天 3 步：先复习到期的 → 再学新词 → 最后练真题/清错题。做 1 张就算赢，剩下的明天还等你。</div>'
'''
if old_footer in t:
    t = t.replace(old_footer, "")

# ============ 事件绑定：welcomeDiag/welcomeSkip/startStage 适配 ============
old_ev = '''    const wd = $("welcomeDiag");
    if (wd) wd.onclick = () => { store.set("coach_intro", "1"); Path.runDiagnostic(() => location.reload()); };
    const ws = $("welcomeSkip");
    if (ws) ws.onclick = () => { store.set("coach_intro", "1"); const wc = document.querySelector(".coach-welcome"); if (wc) wc.remove(); sfx.play("tap"); };'''
new_ev = '''    const ws = $("welcomeSkip");
    if (ws) ws.onclick = () => { store.set("coach_intro", "1"); const wc = document.querySelector(".path-hero .fb-panel"); if (wc) wc.remove(); this.remove(); sfx.play("tap"); };
    const sd = $("startStage");
    if (sd) sd.onclick = () => sfx.play("tap");'''
if old_ev in t:
    t = t.replace(old_ev, new_ev)

open(p, 'w', encoding='utf-8', newline='').write(t)
print('index.js rewritten')

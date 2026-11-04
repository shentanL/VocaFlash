# -*- coding: utf-8 -*-
p = r'backend/frontend/assets/index.js'
t = open(p, encoding='utf-8').read()

# 1) Promise.all 加 status
old = '''  Promise.all([
    apiGet("/api/stats/overview").catch(() => null),
    apiGet("/api/stats/due").catch(() => null),
    apiGet("/api/exam-countdown").catch(() => null),
    apiGet("/api/path/stages").catch(() => null),
  ]).then((rs) => {
    const ov = rs[0], due = rs[1], cd = rs[2], stages = rs[3];
    renderAll(ov, due, cd, stages);
  });'''
new = '''  Promise.all([
    apiGet("/api/stats/overview").catch(() => null),
    apiGet("/api/stats/due").catch(() => null),
    apiGet("/api/exam-countdown").catch(() => null),
    apiGet("/api/path/stages").catch(() => null),
    apiGet("/api/path/status").catch(() => null),
  ]).then((rs) => {
    const ov = rs[0], due = rs[1], cd = rs[2], stages = rs[3], pstat = rs[4];
    renderAll(ov, due, cd, stages, pstat);
  });'''
assert old in t
t = t.replace(old, new)

# 2) renderAll 签名 + 传 pstat 给主卡
old = '''  function renderAll(ov, due, cd, stages) {'''
new = '''  function renderAll(ov, due, cd, stages, pstat) {'''
assert old in t
t = t.replace(old, new)

old = '''      + renderMainCard(diagDone, curStage, stagesList, pathState)'''
new = '''      + renderMainCard(diagDone, curStage, stagesList, pathState, pstat)'''
assert old in t
t = t.replace(old, new)

# 3) renderMainCard 已诊断分支：显示真实进度 + 达标才可打卡
old = '''    const progress = pathState.quests_in_stage;
    const dots = [];
    for (let i = 0; i < Path.QUESTS_PER_STAGE; i++) {
      dots.push('<i class="q-dot' + (i < progress ? ' on' : '') + '"></i>');
    }
    return '<section class="home-panel home-reveal main-panel">'
      + '<div class="panel-glow"></div>'
      + '<div class="panel-inner">'
      + '<div class="stage-badge"><span class="sb-num">' + curStage.id + '</span><span class="sb-tag">第 ' + curStage.id + ' 关</span>'
      + '<span class="sb-score">' + curStage.score_from + ' → ' + curStage.score_to + ' 分</span></div>'
      + '<h2 class="main-title">' + esc(curStage.title) + '</h2>'
      + '<div class="why-box">' + icon('bulb', 14) + ' 为什么做这个：' + esc(curStage.why) + '</div>'
      + '<div class="quest-box home-quest">'
      + '<div class="q-ic tone-gold">' + icon('target', 18) + '</div>'
      + '<div class="grow"><div class="fs14 quest-label">今日唯一任务</div>'
      + '<div class="dim fs13">' + esc(curStage.quest) + '</div></div>'
      + '<div class="q-dots">' + dots.join('') + '</div></div>'
      + '<div class="quest-actions">'
      + '<a class="btn btn-primary btn-lg home-cta" id="startStage" href="' + esc(curStage.deep_link || curStage.href || '/practice?tab=exam') + '">' + icon('play', 15) + '开始今日任务</a>'
      + '<button class="btn btn-ghost" id="questDone">' + icon('check', 15) + '我完成啦</button>'
      + '</div>'
      + '<div class="meta-line">已打卡 ' + pathState.total_quests + ' 次 · 本关进度 ' + progress + ' / ' + Path.QUESTS_PER_STAGE + '</div>'
      + '<div class="path-chain home-path">' + Path.pathHTML(stagesList, pathState) + '</div>'
      + '</div></section>';'''
new = '''    const progress = pathState.quests_in_stage;
    const dots = [];
    for (let i = 0; i < Path.QUESTS_PER_STAGE; i++) {
      dots.push('<i class="q-dot' + (i < progress ? ' on' : '') + '"></i>');
    }
    // 真实达标数据（量化通关：不再"点一下就过"）
    const goal = (pstat && pstat.stages || []).find((s) => s.id === curStage.id);
    const curN = goal ? goal.cur : 0, needN = goal ? goal.need : 1, unit = goal ? goal.unit : '';
    const pct = goal ? Math.round(goal.progress * 100) : 0;
    const goalDone = goal ? goal.done : false;
    const pctTxt = Math.min(pct, 100) + '%';
    const dotsMarkup = (goal && goal.metric === 'words')
      ? '<div class="goal-bar"><div class="goal-fill" style="width:' + pctTxt + '"></div></div>'
      + '<div class="goal-num">' + curN + ' / ' + needN + ' ' + unit + '</div>'
      : dots.join('');
    return '<section class="home-panel home-reveal main-panel">'
      + '<div class="panel-glow"></div>'
      + '<div class="panel-inner">'
      + '<div class="stage-badge"><span class="sb-num">' + curStage.id + '</span><span class="sb-tag">第 ' + curStage.id + ' 关</span>'
      + '<span class="sb-score">' + curStage.score_from + ' → ' + curStage.score_to + ' 分</span></div>'
      + '<h2 class="main-title">' + esc(curStage.title) + '</h2>'
      + '<div class="why-box">' + icon('bulb', 14) + ' 为什么做这个：' + esc(curStage.why) + '</div>'
      + '<div class="quest-box home-quest">'
      + '<div class="q-ic tone-gold">' + icon('target', 18) + '</div>'
      + '<div class="grow"><div class="fs14 quest-label">今日唯一任务</div>'
      + '<div class="dim fs13">' + esc(curStage.quest) + '</div></div>'
      + '<div class="goal-zone">' + dotsMarkup + '</div></div>'
      + '<div class="quest-actions">'
      + '<a class="btn btn-primary btn-lg home-cta" id="startStage" href="' + esc(curStage.deep_link || curStage.href || '/practice?tab=exam') + '">' + icon('play', 15) + '开始今日任务</a>'
      + (goalDone
        ? '<button class="btn btn-ok" id="questDone">' + icon('check', 15) + '达标了，打卡升进度</button>'
        : '<button class="btn btn-ghost" id="questDone" disabled>' + icon('lock', 14) + '还差 ' + Math.max(0, needN - curN) + ' ' + unit + '</button>')
      + '</div>'
      + '<div class="meta-line">已打卡 ' + pathState.total_quests + ' 次 · 本关进度 ' + progress + ' / ' + Path.QUESTS_PER_STAGE + ' · 当前达标 ' + pctTxt + '</div>'
      + '<div class="path-chain home-path">' + Path.pathHTML(stagesList, pathState) + '</div>'
      + '</div></section>';'''
assert old in t
t = t.replace(old, new)
open(p, 'w', encoding='utf-8', newline='').write(t)
print('index status patched')

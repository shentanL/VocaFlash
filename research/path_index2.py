import io
p = "backend/frontend/assets/index.js"
s = io.open(p, encoding="utf-8").read()

# 1) renderAll 计算新状态（heroMsg 定义之后插入）
anchor = '''    const heroMsg = dueN > 0
      ? "先清复习，再学新词 —— 约 5 分钟一轮"
      : (newN > 0 ? "今日复习已清空，可以学新词" : "今日任务全部完成，去练口语或真题吧");
'''
add = '''    // 多邻国式：每日 XP + 路径节点状态
    const todayXP = xp.today(), dgPct = Math.min(100, Math.round(todayXP / DAILY_XP_GOAL * 100));
    const tS = todayStr();
    const studyDone = todayDone > 0;
    const gDone = store.get("vf_grammar_today", "") === tS;
    const eDone = store.get("vf_exam_today", "") === tS;
    const pDone = store.get("vf_pronounce_today", "") === tS;
    const allDone = studyDone && gDone && eDone && pDone;
    let activeIdx = -1;
    if (!allDone) {
      if (!studyDone && (dueN + newN) > 0) activeIdx = 0;
      else if (!gDone) activeIdx = 1;
      else if (!eDone) activeIdx = 2;
      else if (!pDone) activeIdx = 3;
    }
'''
assert anchor in s, "heroMsg anchor not found"
s = s.replace(anchor, anchor + add, 1)

# 2) pathNode 函数（statCard 前插入）
anchor2 = "  function statCard(ic, tone, num, label, sub, href) {"
fn = '''  function pathNode(o) {
    const bubble = o.treasure ? "treasure" : o.done ? "done" : o.active ? "active" : "future";
    let check;
    if (o.done) check = '<span class="node-check on">' + icon("check", 15) + "</span>";
    else if (o.active) check = '<span class="node-check next">' + icon("chevR", 17) + "</span>";
    else check = '<span class="node-check lock">' + icon("lock", 14) + "</span>";
    const inner = '<span class="node-bubble ' + bubble + '">' + icon(o.ic, 28) + "</span>"
      + '<span class="node-info"><span class="node-title">' + o.title + "</span>"
      + '<span class="node-sub">' + o.sub + "</span></span>" + check;
    const idAttr = o.id ? ' id="' + o.id + '"' : "";
    return o.href
      ? '<a class="path-node"' + idAttr + ' href="' + o.href + '">' + inner + "</a>"
      : '<span class="path-node"' + idAttr + '>' + inner + "</span>";
  }
'''
assert anchor2 in s, "statCard anchor not found"
s = s.replace(anchor2, fn + anchor2, 1)

io.open(p, "w", encoding="utf-8", newline="").write(s)
print("index.js state + pathNode OK")

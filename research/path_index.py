import io
p = "backend/frontend/assets/index.js"
s = io.open(p, encoding="utf-8").read()

# ---- 1) 替换 hero 块为学习路径 ----
start = "      + '<section class=\"card hero\">'"
end = "      + \"</div></section>\""
i0 = s.index(start)
i1 = s.index(end, i0) + len(end)
new_hero = '''      + '<div class="page-head" style="position:relative;padding-right:96px">'
      + '<h1>' + greet + '</h1>'
      + '<div class="sub">' + new Date().toLocaleDateString("zh-CN", { month: "long", day: "numeric", weekday: "long" })
      + " · 当前词库：" + esc(DECK_NAMES[dk] || "") + "</div>"
      + '<img class="mascot" src="/static/assets/mascot/duo.svg" alt="VocaFlash 吉祥物" aria-hidden="true">'
      + '</div>'
      + '<div class="card path-card">'
      + '<div class="path-head">'
      + '<div class="grow"><div class="ph-title">' + icon("map", 17) + '今日学习路径</div>'
      + '<div class="fs12 dim" style="font-weight:700">' + heroMsg + "</div></div>"
      + '<div class="daily-goal"><div class="dg-top"><span>每日目标</span><span class="num" id="dgNum">' + todayXP + " / " + DAILY_XP_GOAL + ' XP</span></div>'
      + '<div class="pbar gold"><div id="dgBar" style="width:' + dgPct + '%"></div></div></div>'
      + '</div>'
      + '<div class="chips mb14" id="deckChips">' + chips + '</div>'
      + '<div class="path">'
      + pathNode({ id:"studyNode", ic:"layers", title:"背单词", sub:"复习 " + dueN + " 到期 · 可学新词 " + newN, href:"/study?deck=" + dk, done: studyDone, active: activeIdx === 0 })
      + pathNode({ ic:"target", title:"语法练习", sub:"短题组 5-10 题 · 先易后难 · 答完给口诀", href:"/practice", done: gDone, active: activeIdx === 1 })
      + pathNode({ ic:"grad", title:"真题演练", sub:"浙江 10 套 · 1008 题 · 一题一屏", href:"/practice?tab=exam", done: eDone, active: activeIdx === 2 })
      + pathNode({ ic:"mic", title:"发音挑战", sub:"44 音素 · MFCC 评分 · 5 级麦克风", href:"/pronounce", done: pDone, active: activeIdx === 3 })
      + pathNode({ ic:"award", title:"每日目标达成", sub: allDone ? "今天 4 项全完成，太棒了！" : "完成上面 4 步，点亮宝箱", href:"", done: allDone, active: activeIdx === -1 && !allDone, treasure: allDone })
      + '</div></div>' '''
s = s[:i0] + new_hero + s[i1:]

# ---- 2) chips 绑定更新（不再引用已删除的 dueNum/newNum/ctaStudy/ctaMicro） ----
old_bind = '''        const d = due.decks.find((x) => x.key === k);
        $("dueNum").textContent = d.due;
        $("newNum").textContent = d.new;
        $("ctaStudy").href = "/study?deck=" + k;
        $("ctaMicro").href = "/study?deck=" + k + "&mode=micro";
        sfx.play("tap");'''
new_bind = '''        const d = due.decks.find((x) => x.key === k);
        const sn = $("studyNode");
        if (sn) {
          sn.querySelector(".node-sub").textContent = "复习 " + d.due + " 到期 · 可学新词 " + d.new;
          sn.href = "/study?deck=" + k;
        }
        sfx.play("tap");'''
assert old_bind in s, "chips bind anchor not found"
s = s.replace(old_bind, new_bind, 1)

io.open(p, "w", encoding="utf-8", newline="").write(s)
print("index.js hero -> path replaced")

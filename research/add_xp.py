import io
p = "backend/frontend/assets/app.js"
s = io.open(p, encoding="utf-8").read()

# 1) sfx 工具后插入 xp 工具（找 "/* ---------------- 单词发音" 前插入）
anchor = "/* ---------------- 单词发音（共享 Audio 单例） ---------------- */"
xp_tool = '''/* ---------------- XP 经验值 / 每日目标（多邻国式引导） ---------------- */
const DAILY_XP_GOAL = 30;
const xp = {
  _today() { return new Date().toISOString().slice(0, 10); },
  today() {
    return store.get("xp_date", "") === this._today() ? (parseInt(store.get("xp_today", "0"), 10) || 0) : 0;
  },
  total() { return parseInt(store.get("xp_total", "0"), 10) || 0; },
  add(n) {
    const td = this._today(), cur = this.today();
    store.set("xp_date", td);
    store.set("xp_today", cur + n);
    store.set("xp_total", this.total() + n);
    this.refresh();
    return cur + n;
  },
  refresh() {
    const el = $("navXP");
    if (el) {
      const t = this.today();
      el.textContent = t + " / " + DAILY_XP_GOAL;
      $("navXPPill") && $("navXPPill").classList.toggle("done", t >= DAILY_XP_GOAL);
      const bar = $("navXPBar");
      if (bar) bar.style.width = Math.min(100, t / DAILY_XP_GOAL * 100) + "%";
    }
  },
};

'''
assert anchor in s
s = s.replace(anchor, xp_tool + anchor, 1)

# 2) 导航 nav-right 插入 XP 徽章（streak-pill 后）
old_nav = '+ \'<span class="streak-pill" id="navStreak" title="连续打卡天数">\' + icon("flame", 14) + \'<span class="num" id="navStreakNum">–</span></span>\''
new_nav = (old_nav
  + "\n" + "+ '<span class=\"xp-pill\" id=\"navXPPill\" title=\"今日 XP / 每日目标\">' + icon(\"zap\", 13)"
  + " + '<span class=\"num\" id=\"navXP\">0 / \" + str(DAILY_XP_GOAL) + \"</span>"
  + " + '<span class=\"xp-bar\"><span id=\"navXPBar\" style=\"width:0%\"></span></span></span>'")
assert old_nav in s
s = s.replace(old_nav, new_nav, 1)

# 3) mountNav 末尾调用 xp.refresh()（在 apiGet stats/streak 后；找 catch(() => {}); 结尾锚点）
end_anchor = '  apiGet("/api/stats/streak").then((d) => {\n    const el = $("navStreakNum");\n    if (el) el.textContent = d.streak_days;\n  }).catch(() => {});\n}'
assert end_anchor in s
s = s.replace(end_anchor, '  apiGet("/api/stats/streak").then((d) => {\n    const el = $("navStreakNum");\n    if (el) el.textContent = d.streak_days;\n  }).catch(() => {});\n  xp.refresh();\n}', 1)

io.open(p, "w", encoding="utf-8", newline="").write(s)
print("app.js XP tool + nav OK")

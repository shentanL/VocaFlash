# -*- coding: utf-8 -*-
p = r'backend/frontend/assets/path.js'
t = open(p, encoding='utf-8').read()
old = '''  // 完成今日任务（打卡）
  function completeQuest(stagesList) {
    const st = get();
    const today = new Date().toISOString().slice(0, 10);
    if (st.last_quest_date === today) { toast("今天已经打过卡啦，明天再来", "gold"); return st; }
    st.last_quest_date = today;'''
new = '''  // 完成今日任务（打卡）—— 数据驱动校验：真实达标才允许打卡，杜绝"点一下就过"
  async function completeQuest(stagesList) {
    const st = get();
    const today = new Date().toISOString().slice(0, 10);
    if (st.last_quest_date === today) { toast("今天已经打过卡啦，明天再来", "gold"); return st; }
    // 校验当前关卡真实达标
    try {
      const status = await apiGet("/api/path/status");
      const goal = (status.stages || []).find((s) => s.id === st.stage_id);
      if (goal && !goal.done) {
        toast("还差 " + Math.max(0, goal.need - goal.cur) + " " + (goal.unit || "") + " 才能打卡——先去完成真实任务", "err", 4200);
        return st;
      }
    } catch (e) { toast("校验失败：" + e.message, "err"); return st; }
    st.last_quest_date = today;'''
assert old in t
t = t.replace(old, new)
# completeQuest 现在异步，调用处需 await（index.js 已 await）
open(p, 'w', encoding='utf-8', newline='').write(t)
print('completeQuest data-driven')

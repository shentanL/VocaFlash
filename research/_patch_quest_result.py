# -*- coding: utf-8 -*-
p = r'backend/frontend/assets/path.js'
t = open(p, encoding='utf-8').read()
old = '''  // 完成今日任务（打卡）—— 数据驱动校验：真实达标才允许打卡，杜绝"点一下就过"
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
    st.last_quest_date = today;
    st.total_quests += 1;
    st.quests_in_stage += 1;
    // 满 3 次推进阶段
    if (st.quests_in_stage >= QUESTS_PER_STAGE) {
      const next = stagesList.find((s) => s.id === st.stage_id + 1);
      if (next) {
        st.stage_id = next.id;
        st.quests_in_stage = 0;
        st.score_est = next.score_from;
        save(st);
        sfx.play("levelup");
        toast("升段！进入「" + next.title + "」阶段，预计 " + next.score_from + " 分", "gold", 5000);
      } else {
        save(st);
        toast("你已经到顶啦，保持手感，冲刺 146！", "gold");
      }
    } else {
      save(st);
      toast("打卡成功 +1（" + st.quests_in_stage + " / " + QUESTS_PER_STAGE + "），再完成 " + (QUESTS_PER_STAGE - st.quests_in_stage) + " 次进下一阶段", "ok", 4000);
    }
    return st;
  }'''
new = '''  // 完成今日任务（打卡）—— 数据驱动校验：真实达标才允许打卡。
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
  }'''
assert old in t
t = t.replace(old, new)
open(p, 'w', encoding='utf-8', newline='').write(t)
print('completeQuest returns structured result')

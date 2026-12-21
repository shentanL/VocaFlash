# V3 阶段 A · 只读审计报告（V3-AUDIT）

> 日期：2026-12-01 · 方式：只读代码 + 只读数据库查询（未改任何数据/逻辑）
> 结论：V2 核心链路（答题 → FSRS → 到期队列）整体成立；P0 三处确认存在，详见 §3。

---

## 1. 模块关系图

```
frontend/assets/study.js ── POST /api/sessions/start ──▶ routers/study.py
                                                          │
                                      ┌───────────────────┴──────────────────┐
                                      ▼                                      ▼
                        core/scheduler.py (build_session_plan)      core/level.py (deck_quota/L1-L10)
                                      │                                      │
                                      ▼                                      ▼
                        core/study.py (StudyService.start_session)
                          ├─ 到期卡：db.due_words (R ÷ 频率排序)
                          ├─ 补足卡：db.learned_words (排除近3天)
                          ├─ 新词卡：db._new_words_tiered (分层)
                          └─ 昨日续接：db.last_unfinished_cards (新)
                                      ▼
                              study_sessions + session_cards
                                      │
        frontend 四档自评/拼写 ── POST /api/sessions/{id}/answer ──▶ StudyService.answer
                                      │
                        ┌─────────────┴──────────────┐
                        ▼                            ▼
              core/srs.py (FSRS review)      session_answers 落库
              py-fsrs≥6.3, retention=0.9     (quality/rt/event_type/is_formal)
                        │
                        ▼
              db.upsert_review_state (stability/difficulty/due/mastered…)
                        │
                        ▼
              next_unanswered_card → 下一张（含重学卡）
```

其它域：practice（语法/真题）、translate、phrases（固定搭配 FSRS）、tutorials、wrongs（错题本）、essay（作文）、speech、palace（记忆宫殿）、stats、decks。

## 2. 数据流（逐字段）

```
答题入口 answer(session_id, word_id, quality, response_time_ms, spelling)
  → 会话校验（未结束、未重复答）
  → 拼写判定（spelling 严格全等；spelling 会话强制 quality 5/1）
  → is_formal = (rs 为空 或 due_date ≤ 今天)   ← FSRS 是否更新的闸门
  → srs.review(state, quality, today) → {interval_days, due_date, stability, difficulty, …}
  → mastered = 1 if interval_days ≥ 21        ← ⚠ P0-3.1 单点判定
  → upsert_review_state(...)   + add_answer(event_type=first_learn/formal_review/extra_practice/spelling…)
  → 答错且非重学 → requeue_card(排本轮末尾)
  → quality<5 → collect_word_by_id(生词本)
  → 返回 next_card / session_done
```

`session_answers` 现有列：`id, session_id, word_id, quality, response_time_ms, is_new, answered_at, event_type, is_formal, modality`。
`review_state` 现有列：`word_id, n, interval_days, ease, due_date, consecutive_correct, consecutive_wrong, mastered, stability, difficulty, fsrs_state, fsrs_step, last_review, reps, lapses, collected`。

## 3. 问题清单（按 MASTER PROMPT 顺序）

### P0-3.1 掌握状态 ✅ 确认

`study.py`：`mastered = 1 if result["interval_days"] >= MASTERED_INTERVAL_DAYS(21) else 0`
`db.due_words`：`AND COALESCE(r.mastered,0)=0` 直接把它当队列排除条件。
→ 单次 21 天间隔即永久退出队列；无巩固阶段、无重检、无遗忘回队。**71 处引用，改造成本可控。**

### P0-3.2 评分校准 ✅ 确认

`session_answers` 只有 `quality / response_time_ms / spelling(仅存在拼写会话) `；**没有**：是否首次答对、提示次数、是否看答案、拼写尝试次数、是否依赖图片。前端门禁的 attempts/sawAnswer 状态存在但未上报。→ 客观与主观无法校准。

### P0-3.3 配额冲突 ✅ 确认

- `level.py deck_quota`：专升本 → (30, 70)，注释「一轮 100」
- `study.py:402`：`_total_target = 50`（专升本每轮目标）
- `study.py:432`：二轮 `review_words = 50`（专升本）
- 结论：**每日配额 30 新/70 复；每轮目标 50（新≤30，其余复习）**。代码行为确定，但常量分散三处、注释互相矛盾，且首页/学习页口径易漂移。→ 需唯一配置源。

### P1 遗留

- 无 24H/7D/30D 延迟测试体系（有 `daily_stats`、`rhythm_log`，非能力测量）
- 无个人薄弱词池（错词本 wrong_questions 是练习错题，非词汇薄弱度）
- 阅读训练存在但无错因归因（wrong_questions.reason 字段已加，未全程使用）
- 统计面板以「张数/天数」为主，无保持率指标

## 4. 风险清单

| 风险 | 等级 | 缓解 |
|---|---|---|
| mastered=0 的已掌握词回流队列（若改判定口径） | 高 | 迁移回填时保持队列行为不变（见 B1 方案），只改「未来的状态流转」 |
| 客观行为列改造触碰前端 gate 流程 | 中 | 前端只加字段，不改判定；后端默认值向后兼容 |
| 配额统一若改错数值 | 高 | 数值照抄现行行为（30/70/50/100），只删重复来源；跑既有 453 测试锁行为 |
| 迁移失败 | 中 | 守卫式 ALTER（幂等）；先备份 vocabflash.db |
| 测试基线 453 passed / 3 skipped（2026-11-26 实测） | — | 每次阶段后全量回归 |

## 5. B1 方案（掌握状态机，已定稿）

新增 `review_state.mastery_state`（learning / consolidating / long_term / relearning）+ `mastery_src`（fsrs / legacy）。

| 当前状态 | 事件 | 下一状态 |
|---|---|---|
| * | 正式复习 Again | relearning |
| learning | 正式复习正确且 interval≥21 | consolidating |
| consolidating | 正式复习正确且 interval≥21 且 reps≥4 且 lapses=0 | long_term |
| relearning | 正式复习正确（interval 重算） | learning |
| long_term | 正式复习 Again | relearning |

- `mastered` 列保留并 = 1 当且仅当 state ∈ {long_term}（队列排除逻辑不变，只是由状态机驱动）。
- 迁移回填：mastered=1 → long_term + mastery_src='legacy'（**不改变现有队列行为**，诚实标注来源）；mastered=0 → learning。legacy 词第一次 lapse 后走新规则。
- FSRS 原始字段（stability/difficulty/due/reps/lapses）**不修改**，状态机只读它们。

## 6. B3 方案（配额唯一源，已定稿）

新建 `app/core/plans.py`：

```python
DECK_PLANS = {
  "zhuanshengben": {"new_daily": 30, "review_daily": 70, "round_total": 50},
  "zhongkao":      {"level_based": True},   # round_total = new_daily + review_daily（等级配额）
  "cet4":          {"level_based": True},
}
```

`deck_quota()`、一轮目标、二轮目标全部改读此源；数值与现行行为完全一致，仅消除三处散落常量。

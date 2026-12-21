# FINAL_LEARNING_ENGINE_SPEC

> 统一学习事件的真实字段与职责边界。依据 `ability_events`、`session_answers`、`review_state`、
> `delayed_tests`、`reading_causes` 实际 schema。

## 一、事件模型

### 1. 背单词答题（`session_answers`）

实际字段包括：`session_id, word_id, quality, answered_at, event_type, is_new, response_time_ms,
first_try_correct, attempts, saw_answer, hints_used, spelling` 等（以 `PRAGMA table_info` 为准）。

- 一次作答只写一行；重复提交被服务端拒绝（测试 `test_duplicate_answer_is_rejected`）。
- `event_type` 区分正式复习 / 强化练习；只有正式复习参与 FSRS 与状态机。
- 会话结算是增量入账（`daily_settlements`），同一会话补答不会重复累计。

### 2. 四维训练（`ability_events` + `word_ability`）

```
ability_events(word_id, dim, mode, correct, quality, ts, source, meta)
word_ability(word_id, dim, attempts, correct, last_ts)
```

- `dim`：meaning / recall / spelling / context，一题一维，不混算。
- `mode`：`training:*`（基础/多义/词性/近义/词形/完形）或 `reading`。
- 完形题没有单词 id，`word_id=NULL`，`meta=source|no`，仍计入 context 维度。
- 训练不写 `review_state`（测试 `test_modes_do_not_touch_fsrs`）。

### 3. 延迟验证（`delayed_tests`）

```
word_id, window_hours(24/168/720), due_at, tested_at, correct, status
```

- 首次学会自动排期，幂等；到期才可测。
- 未测不计入分母；测了才写 `tested_at/correct`。
- 不改 FSRS 排程，只作为长期保持率证据。

### 4. 阅读（`reading_causes` + `reading_explanations`）

- 判分：服务端用真题答案，不信任前端；计入 context。
- 错因：用户从 9 个白名单标签中选 1–3 个，写明是「自报错因」，不自动推断。
- 解析：AI 生成 JSON → 证据必须在原文中连续匹配 → `ai_draft`；匹配失败 → `ai_unverified`；
  没有人工审核前不得称「官方解析」。

## 二、能力维度职责

| 维度 | 测什么 | 不测什么 |
|---|---|---|
| meaning | 看到词能否选出正确释义 | 不测拼写 |
| recall | 看到中文能否主动写出单词 | 不测选择猜测 |
| spelling | 听音/看义写词 | 不做发音评分 |
| context | 例句/真题语境中选词 | 不把阅读答错直接判为「单词不会」 |

## 三、自适应闭环（当前实现程度）

已实现：
```
训练 → ability_events → word_ability → ability_weak → 专项训练选词优先 → 再训练
```
- `ability_weak` 门槛：attempts ≥ 2 且正确率 < 60%。
- 今日中心展示薄弱维度与词数，推荐专项训练。

未实现（明确缺口）：
- 薄弱词进入「每日背单词队列」的配额与位移控制；
- 不同维度的训练间隔/每日重复上限；
- FSRS 与能力回灌的联合调度（当前刻意隔离，避免污染排程）。

## 四、统计口径

- 首次正确率、重复率、保持率均由 `session_answers` 真实记录计算；窗口函数查询带样本量。
- 严格保持率只认 `event_type=formal_review`；宽口径含强化练习，仅参考，不冒充长期保持率。
- 样本不足返回 `insufficient=true`，不补零、不外推。

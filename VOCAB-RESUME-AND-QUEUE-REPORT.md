# 背单词：续学修复 + 队列排序方案 · 实施报告

- 日期：2026-11-17
- 范围：`backend/app/{db.py, core/study.py, core/memory_tools.py, core/synonyms.py, routers/study.py}` + 前端 `assets/{study.js, index.js}` + 测试 `tests/test_study.py`
- 测试基线：全量 **382 passed / 1 skipped**（修复前 370 passed / 1 skipped）

---

## 一、续学 BUG（已修复）

### 1.1 用户现象

> 「今天背的新单词，15 号就已经背过了，因为点击了上次还没学完的按钮。」

同一个背单词页面出现**两个**"继续"按钮：
1. localStorage 前端进度条（`progressLoad("study")`，24h 有效）
2. 后端未结束会话条（`/api/sessions/pending`）

### 1.2 根因（数据已验证）

| 事实 | 证据 |
|---|---|
| 两套续学机制并存 | `study.js` 同时渲染 `resumeBtn` 与 `pendResume`，无去重 |
| pending 不过期 | 会话 584（11-12 开始）一直未结束 |
| 旧快照过期 | 584 剩 32 张"新词"卡，**32/32 已在会话 585（11-15）答过** |
| 重复计新词 | 答题时沿用会话创建时的 `is_new` 快照，已学词被重复计入"今天的新词" |
| 统计归属错误 | 答题按会话开始日归属，跨天续学把今天的答题记到旧日期 |

### 1.3 修复措施

| 措施 | 说明 |
|---|---|
| 只保留一套续学入口 | 删除 localStorage 恢复条；首页与学习页统一走后端 pending |
| pending 同日校验 | 只认"今天开始"的未完成会话；隔天旧会话查询时自动收尾结算 |
| 开新会话收尾旧会话 | `start_session` 前关闭该词库全部未结束会话（唯一 pending） |
| 续学逐卡重校验 | 已学过的"新词"、今天已复习的卡丢弃；重学队列保留 |
| is_new 实时判定 | 答题前无复习记录才是新词；重学卡沿用首次判定 |
| 答题时间戳 | `session_answers.answered_at`（含老库迁移）；统计按答题日归属 |
| 主动放弃 | 新增 `POST /api/sessions/{id}/abandon`，恢复条带放弃按钮 |
| 开新会话二次确认 | 有 pending 时弹「继续上次 / 开始新的」 |

### 1.4 数据修复效果（生产库）

- 会话 584 自动收尾（`ended_at=2026-11-17T21:27:32`）
- 11-12 统计补账：复习 50 → **120**（+70 条从未落账的答题）、正确 77 → **146**、错误 0 → **1**
- 32 张重复"新词"卡已全部拦截

---

## 二、队列排序（已实现）

### 2.1 规则与依据

| # | 规则 | 依据 |
|---|---|---|
| 1 | 复习卡按可提取性 R 升序（最可能忘的先），同档按真题频率 | Anki 官方 manual：relative overdueness / ascending retrievability（大积压场景） |
| 2 | 每日种子扰动：同一天稳定、隔天变化 | Anki 官方警告：「固定顺序可被上下文猜测 → 记忆更弱」 |
| 3 | 形近/同义词至少隔 5 张 | Tinkham 1993/1997、Waring 1997、Nation 2000/2001：语义聚类产生前摄干扰 |
| 4 | 前 2 张热身（前 8 里最短、最熟、不同簇） | Anki 官方 easy-first 偏好；FSRS 社区模拟「先易后难 retention 更稳」 |
| 5 | 每 5 张复习插 1 张新词 | Anki 官方 "Mix with reviews" 选项；Bjork & Bjork 2011 交错效应；防中断丢新词 |

### 2.2 实现要点

- `db.due_words` / `db.learned_words` 统一暴露 `_prio = R ÷ 真题频率权重`
- `study._order_review_cards`：R 排序 → 有图优先（同档次级键）→ 每日扰动 → 热身前缀 → 语义簇贪心排布
- 语义簇索引：形近词组 + 同义词组合并（2796 词，进程内 `lru_cache` 复用）
- 闯关/无尽模式保持原关卡取词顺序（不套用学习队列排序）
- 「有图先上」降级为同档次级键，不再打乱风险顺序

### 2.3 实测

- 真实队列 60 张：R 单调升序、语义簇冲突 **0** 个
- 真实 API：68 张 = 20 新 + 48 复习；位置 1–5 复习 → 6 新词 → 7–11 复习 → 12 新词

---

## 三、测试

| 测试类 | 用例数 | 覆盖 |
|---|---|---|
| `TestStaleResumeGuard` | 7 | 隔天会话不进 pending / 自动收尾 / 续学重校验 / 保留重学卡 / 实时新词判定 / 放弃 / 按答题日结算 |
| `TestQueueOrdering` | 5 | R 排序 / 新词交错 / 簇间隔 / 每日扰动 / 热身 |
| 全量回归 | **386 passed, 3 skipped** | 无失败（新增 6 用例后）|

---

## 四、部署状态

- 服务器已重启加载新代码（`http://127.0.0.1:8301`，health 200）
- 启动方式：`backend\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8301`

---

## 五、二轮复习 + 拼写门禁（方案 v2，已实施）

### 1. 词库两生命周期

| 阶段 | 判定（core 池口径，与进度环一致） | 会话构成 |
|---|---|---|
| 一轮 | `learned_pool < pool` | 保持现状：19–25 新词 + 50 复习 |
| 二轮起 | `learned_pool >= pool` | **新词 0 + 全部复习**，复习卡强制拼写 |

判定实时查询、不缓存；给词库加词后自动回到一轮。

### 2. 拼写门禁（只锁复习卡）

- **新词首学不锁**（合意难度：没见过就拼 = 必错 = 纯挫败），复习卡全部锁。
- 门禁卡正面：**中文释义 + 音标 + 例句（目标词及全部变形挖空 `____`）+ 半盲输入格（第 1/4/7… 字母已给）+「检查拼写」「看答案」**；`word` 字段不下发（只给 `word_secret` 供前端即时判定），**不显示配图**（库里存在「词卡样式」的图，图上直接印单词，会泄露答案）。
- 判定：拼对 → 翻面 + 自评（5/3/1）；拼错第 1 次 → 标红「再试一次」；拼错第 2 次或点「看答案」→ 翻面看答案、计「不认识」、自动进生词本、排本轮队尾重学。
- **服务端复判**：`answer(spelling=...)` 对门禁卡重新校验，拼错强制 `quality=1`（防前端篡改）；大小写/连字符/撇号不计错。

### 3. 复习量：保持上限 + 加量按钮

二轮仍按等级配额（专升本 50/天）；完成页按钮在 `due_remaining > 0` 时显示 **「再加一轮（还有 N 个到期）」**，会话页顶部同时提示未清数量。

### 4. 排序（沿用 2026-11 队列方案）

R 升序（最可能忘的先）+ 每日种子扰动 + 语义簇间隔 ≥5 + 前 2 张热身 + 一轮模式每 5 复习插 1 新词；二轮无新词即纯风险序。

### 5. 验证

| 层 | 结果 |
|---|---|
| 单元测试 `TestRoundTwoSpellGate` | 6 用例（二轮 plan/门禁、一轮新词不锁、拼错强制 1、拼对保留自评、MICRO、睡前不锁）|
| 副本库 API（1446/1446 二轮） | `round=2 / new=0 / review=50 / due_remaining=467`；50 张卡全部 `spell_required=true`、`word=""` |
| 拼错 | `quality=1, spell_ok=false`，自动进生词本，next_card 同词（本轮重学）|
| 拼对 | `quality=3 保留, spell_ok=true` |
| 副本库 API（1427/1446 一轮） | `round=1 / new=19 / review=50`；**新词 0/17 锁、复习 50/50 锁**；新词显示单词、复习卡隐藏 |
| 真实浏览器（Edge headless） | 正面：释义+音标+例句挖空+9 格 3 提示、无单词、无图；拼错不翻面；拼对翻面显示 `so-called`；自评 3 颗按钮 → 下一张仍是门禁卡 |

---

## 六、本次改动文件清单

```
backend/app/core/study.py         （二轮判定 / 拼写门禁 / 服务端拼写复判）
backend/frontend/assets/study.js  （门禁卡正面 / 三次判定 / 加量按钮 / 二轮提示）
backend/frontend/assets/app.css   （门禁卡样式）
backend/tests/test_study.py       （新增 TestRoundTwoSpellGate 6 用例）
```

> 以下为本次工作**之前**就存在的未提交改动，未纳入本次范围：
> `backend/tools/*.py`、`start.bat`、`start_hidden.vbs`、`stop.bat`、`backend/models/`、
> `backend/tools/{cleanup_wrong_images,clip_score_images,prune_to_accuracy,revalidate_tags,scene_progress}.py`

# VocaFlash 固定搭配（短语）学习机制（2026-11-23，FSRS 版）

> 依据：`app/core/phrases.py`、`app/routers/phrases.py`、`app/db.py` 的 `phrase_*`、`frontend/assets/study.js` 的 `renderPhrase / renderPhraseAll`
> 本次改造依据 `VOCAFLASH_PHRASE_AGENT_MASTER_PROMPT.md`，实现说明与代码一致。

---

## 1. 数据源

| 文件 | 条数 | 说明 |
|---|---|---|
| `app/data/phrase_detail.json` | **496** | 卡片正文（释义/分类/例句/同义词/用法/辨析） |
| `app/data/phrase_core500.json` | **496**（本次去重，原 500） | 真题频次排名；重复项保留**首次**出现的名次 |

两文件短语集合完全一致（0 缺卡、0 多余）。

### 统一分类（5 类，浙江统招专升本固定搭配口径）

动词短语 386、形容词/副词短语 56、介词短语 35、固定句式 19（核心 496 条）。
词库全库 1424 条：动词短语 768、形容词/副词短语 249、介词短语 217、固定句式 126、数量短语 64。
旧 13 类已全部合并为 5 类，三份数据源分类一致、无重复短语。

### 内容缺失（保留空值，不编造）

`usage` 空 1 条、`diff` 空 2 条；前端显示「暂无补充」，不留破版。

---

## 2. 每日配额（2026-12-21 按考期重构）

默认考试日 `2027-04-01`（可用环境变量 `VOCAFLASH_PHRASE_EXAM_DATE` 覆盖），目标完成日 = 考前 21 天（`2027-03-11`）。复习与新学**分开配额**：

- 新学：按「未学数 ÷ 距目标日天数」动态计算，最低 10 / 天，最高 20 / 天；学完归零。
- 复习：按「到期积压 ÷ 距目标日天数」动态计算，最低 10 / 天，最高 20 / 天；无到期归零。
- 总计划上限 = 新学配额 + 复习配额（当前最多 20 / 天：10 复习 + 10 新学）。
- 旧数据中 `stability IS NULL` 的历史已学短语不再被跳过，进入到期复习队列，首次评分时建立 FSRS 状态。
- `done_days` 仍取 `phrase_done` 天数（每天一条，重复点击完成不增加）；进度条显示总进度（已学 / 496）与今日进度。

---

## 3. 今日计划（`today_plan`）

返回字段新增：`total_phrases` / `learned` / `unlearned` / `progress_pct` / `exam_date` / `target_date` / `days_to_exam` / `days_to_target` / `review_quota` / `new_quota`。

顺序固定：

1. **到期/逾期短语优先**：`stability` 非空且 `due_date <= today`，按「最逾期 → stability 低」排序
2. 若到期数 < 配额，用**未学过的短语**补足
3. 到期数 ≥ 配额时只排配额内，**剩余到期数显式返回**（`remaining_due`）

同一短语当天已完成正式评分 → 不再出现在计划里（`phrase_formal_today`）。

### 新短语排序（沿用原规则）

1. 命中今日复习过的单词 → `hit_rank=0`
2. 命中今日新学单词 → `hit_rank=1`
3. 其他 → `hit_rank=2`

同档内：语法难度升序 → `phrase_core500` 名次。单词匹配要求 **≥4 字母 + 词边界**（`take` 不会命中 `undertake`，`to/of/a` 不算）。

### 返回字段

| 字段 | 含义 |
|---|---|
| `per_day` | 当天任务总上限 |
| `due_count` | 当前到期/逾期总数（未排入前） |
| `due_in_plan` | 本轮计划中的到期数 |
| `new_in_plan` | 本轮计划中的新学数 |
| `remaining_due` | 本轮排完后仍待复习的到期数 |
| `new_remaining` | 还没学过的短语数 |
| `done_today` | 今天是否已点「完成」 |
| `cards[].event_type` | `review`（到期复习）/ `first_learn`（新学） |
| `cards[].is_formal` | 是否正式复习（更新 FSRS） |
| `cards[].state` | `unlearned` / `learning` / `long_term` |

---

## 4. 评分：四档 → FSRS

| 按钮 | rating | FSRS Rating |
|---|---|---|
| 忘了 | 1 | Again |
| 很费力 | 2 | Hard |
| 正常想起 | 3 | Good |
| 轻松 | 4 | Easy |

- 旧客户端 `{phrase, correct}` 兼容：`true → Good(3)`、`false → Again(1)`
- 后端校验 rating ∈ {1,2,3,4}，非法值返回错误
- 使用项目**同一个** FSRS Scheduler 实例（`app/core/srs.py` 的 `_scheduler`，desired_retention=0.9、确定性调度、无 fuzzing）
- 每次正式评分更新：`due_date`、`interval_days`、`stability`、`difficulty`、`fsrs_state`、`fsrs_step`、`reps`、`lapses`、`last_review`

---

## 5. 正式复习 vs 额外练习

| 类型 | 判定 | 效果 |
|---|---|---|
| **正式复习** | 首次学习（无记录）/ 旧数据无 FSRS 状态 / `due_date <= today` | 更新短语 FSRS |
| **额外练习** | 未到期时主动练习（`formal=false` 或全部回顾） | 只写事件与 correct/wrong，**不改任何 FSRS 字段** |

- 旧数据（迁移前 290 条中部分无 `stability`）**不反向伪造评分**：第一次被正式评分时才建立 FSRS 状态
- 阅读卡片、打开错题本、查看历史 → 不触发任何更新

---

## 6. 掌握状态（三档）

| 状态 | 条件 |
|---|---|
| **未学习** `unlearned` | 无 `phrase_review` 记录 |
| **复习中** `learning` | 有记录，但未达长期保持 |
| **长期保持** `long_term` | `fsrs_state = 2`（Review）**且** `interval_days >= 30` |

- `LONG_TERM_DAYS = 30` 是唯一常量（`phrases.py`），不得另设阈值
- 「长期保持」只是统计标签，**仍按期复习**；后续答「忘了」会回到复习中

---

## 7. 错题本

`GET /api/phrase/mistakes` 返回两组：

- `again`：最近一次评分为「忘了」(1) 的短语 —— **真错题**
- `hard`：最近一次评分为「很费力」(2) 的短语 —— 提示性，与错题分开

每条含：短语、释义、分类、下次复习日、当前状态、最近一次作答时间。
到期后自动回到今日计划；点开错题本只读，不改 FSRS。

---

## 8. 全部短语回顾

`GET /api/phrase/all?cat=` 返回全部 496 条（可按分类筛选），标记 `mode=extra_practice`、`is_formal=false`。

- 入口：今日计划完成后 / 无到期复习时
- **不改**任何未到期短语的 FSRS 状态

---

## 9. 幂等与并发

| 机制 | 实现 |
|---|---|
| 请求幂等 | `phrase_event.request_id` 唯一索引；同 id 返回首次结果（`cached=true`） |
| 同日唯一正式评分 | 部分唯一索引 `ux_phrase_event_formal(phrase, day) WHERE formal=1` |
| 事务原子性 | `phrase_review_atomic()`：事件 + FSRS 更新同一事务，失败整体回滚 |
| 前端防连点 | 提交后按钮全禁用；后端仍独立保证幂等 |

两个不同 `request_id` 视为两次独立作答（第二次未到期 → 额外练习）。

---

## 10. 统计口径（`GET /api/phrase/stats`）

| 字段 | 定义 |
|---|---|
| `total_phrases` | 496（去重短语数） |
| `learned` | `phrase_review` 行数 |
| `unlearned` | 总数 − 已学 |
| `learning` | 已学 − 长期保持 |
| `long_term` | Review 态且间隔 ≥30 天 |
| `due` | 当前到期/逾期数 |
| `again_count` | 最近一次为「忘了」的短语数 |
| `done_days` / `per_day` / `done_today` | 学习天数 / 每日配额 / 今日是否完成 |
| `long_term_threshold_days` | 30（对外暴露，避免前端硬编码） |

**口径**：全部是「短语数」，不是作答次数；同一短语多次作答只更新一行。

---

## 11. 接口

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/phrase/today` | 今日计划（新字段见 §3） |
| POST | `/api/phrase/review` | `{phrase, rating, request_id?, formal?}`；兼容 `correct` |
| POST | `/api/phrase/done` | 标记今天完成（幂等） |
| GET | `/api/phrase/mistakes` | 错题本（again / hard 分开） |
| GET | `/api/phrase/stats` | 统计 |
| GET | `/api/phrase/all?cat=` | 全部回顾（额外练习） |
| GET | `/api/phrase/categories` | 分类及数量 |

---

## 12. 与其他模块的边界

- 短语 FSRS 状态存 `phrase_review`，与单词 `review_state` **完全隔离**
- 单向读取：短语选题可读今日单词复习/新学词，反向不成立
- 翻译模块的 `phrase` 字段与短语库保持独立，本版本未做联动
- 不写 `session_answers`，不影响单词每日统计

---

## 13. 数据迁移说明

- 新增表 `phrase_event`（作答事件）+ `phrase_request`（保留）
- 新增部分唯一索引两枚（request_id / 同日正式唯一）
- `phrase_core500.json`：500 → 496（删除 4 条重复，保留首次名次）
- 旧 `phrase_review` 290 行**全部保留**；无 `stability` 的旧记录不伪造评分，首次正式评分时建立 FSRS 状态
- 迁移全部使用 `CREATE TABLE/INDEX IF NOT EXISTS`，可重复执行

---

## 14. 已知边界

1. 旧数据（迁移前已学的 290 条）大多没有 FSRS 排程，只有被「全部回顾」正式评分后才会进入复习循环
2. 短语仍以英文短语为主，中文释义只作背面内容，不参与判分
3. 无语音、无 AI 对话、无用户自建短语（本版本冻结）

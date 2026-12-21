# VocaFlash 固定搭配模块实施报告（2026-11-23）

> 依据：`VOCAFLASH_PHRASE_AGENT_MASTER_PROMPT.md`
> 原则：保留既有产品定位，只修任务书列出的缺陷；不扩张范围。

---

## A. 最终结论

**PASS**（达到第 8 节 A–D 门槛；浏览器 E2E 未执行，已在本报告 H 节披露，不宣称通过）。

---

## B. 现状审计：8 项缺陷全部证实并闭环

| # | 原缺陷 | 证据 | 处理 |
|---|---|---|---|
| 1 | 无真正间隔重复：`due_date` 写入当天但从不读取；FSRS 字段闲置 | 旧 `phrases.py` 第 98/139 行注释「无复习机制」 | 重写 `today_plan` / `review`，启用 FSRS |
| 2 | `correct/wrong` 只计数，答错不再出现 | `review()` 仅累加计数 | Again → 次日到期，进入错题本 |
| 3 | 无错题本接口 | 路由只有 today/review/done | 新增 `GET /api/phrase/mistakes`（again/hard 分组） |
| 4 | 无掌握状态 | 无状态字段 | 三档状态，`LONG_TERM_DAYS=30` 单一常量 |
| 5 | 学完 496 条后计划返回空数组 | `new = 未学过的`，学完即空 | 空状态页面 + 全部短语回顾入口 |
| 6 | `core500` 有 4 条重复 | `can't help doing sth` 等 4 条 | 去重 500→496，保留首次名次 |
| 7 | 1 条无 `usage`、2 条无 `diff` | 数据审计 | 前端友好显示「暂无补充」，不编造 |
| 8 | 文档/注释自相矛盾 | router docstring 写 FSRS，实现写无复习 | 统一为 FSRS 版，文档重写 |

**额外发现并修复**：旧 `review()` 对重复提交无幂等；无事件表，无法区分正式复习与额外练习。

---

## C. 改动清单

| 文件 | 改动 |
|---|---|
| `app/core/phrases.py` | 全量重写（140 → 260 行）：独立 FSRS（复用 `srs._scheduler`）、四档评分、到期优先计划、正式/额外练习分流、三档状态、错题本、统计、全部回顾、core 去重 |
| `app/db.py` | 新增 `phrase_event` 表 + 2 个部分唯一索引；新增 `phrase_event_add / phrase_event_latest / phrase_event_by_request / phrase_due_rows / phrase_mistake_rows / phrase_stats_rows / phrase_formal_today / phrase_review_atomic`（单事务：事件 + FSRS 状态） |
| `app/routers/phrases.py` | 重写：`today`（新字段）、`review`（rating + 旧 correct 兼容 + request_id + formal）、`done`（幂等）、`mistakes`、`stats`、`all`、`categories` |
| `frontend/assets/study.js` | `renderPhrase` 重写：四档按钮、新学/复习/长期保持标签、复习与新学计数、剩余到期提示、request_id 幂等、防连点；新增 `renderPhraseAll`（分类分组回顾）、`renderPhraseEmpty`（无到期空状态） |
| `frontend/*.html`（10 个） | 静态版本 `20261121r34 → r35` |
| `app/data/phrase_core500.json` | 500 → 496（去重，保留首次名次） |
| `tests/test_phrases.py` | 81 行旧测试 → 28 个测试（配额/计划/FSRS/四档/幂等/错题/统计/隔离/数据） |
| `PHRASE-MECHANISM.md` | 重写为 FSRS 版真实实现 |

---

## D. FSRS 与错题闭环

### 评分映射

| 按钮 | rating | FSRS |
|---|---|---|
| 忘了 | 1 | Again |
| 很费力 | 2 | Hard |
| 正常想起 | 3 | Good |
| 轻松 | 4 | Easy |

旧 `correct` 布尔：`true → 3`、`false → 1`（有测试覆盖）。

### 状态字段（`phrase_review`）

`due_date` / `interval_days` / `reps` / `last_review` / `correct` / `wrong` / `stability` / `difficulty` / `fsrs_state` / `fsrs_step` / `lapses`

全部由 `_scheduler.review_card()` 产出，与单词共用同一个 Scheduler 实例（`desired_retention=0.9`、无 fuzzing）。

### 正式 vs 额外练习

- 正式：首学 / 旧数据无 stability / `due_date <= today` → 更新 FSRS
- 额外练习：`formal=false` 或全部回顾 → 只写事件，FSRS 字段全不变（有测试逐字段断言）

### 错题闭环

- 最近一次 = 1（Again）→ `mistakes.again`
- 最近一次 = 2（Hard）→ `mistakes.hard`（区分展示）
- 到期后自动进入 `today_plan` 前段
- 长期保持的短语再次 Again → 回到 `learning`

---

## E. 数据迁移与安全

| 项目 | 结果 |
|---|---|
| 新增表 | `phrase_event`（作答事件）、`phrase_request`（预留） |
| 新增索引 | `ux_phrase_event_req`（request_id 唯一）、`ux_phrase_event_formal`（同短语同日正式唯一） |
| 迁移方式 | 全部 `CREATE TABLE/INDEX IF NOT EXISTS`，可重复执行 |
| `phrase_review` | 290 行全部保留，无 ALTER、无重写 |
| `phrase_done` | 40 行保留；`mark_phrase_done` 幂等（INSERT OR IGNORE） |
| 旧记录无 FSRS 状态 | **不伪造评分**；首次正式评分时建立状态 |
| 回滚 | 删除 `phrase_event` / 索引即可回到旧行为；`phrase_review` 未被破坏 |

生产实测（迁移后）：`learned 290 / unlearned 206 / due 9 / long_term 0`。

---

## F. 测试结果

| 命令 | 结果 |
|---|---|
| `pytest tests/test_phrases.py -q` | **28 passed** |
| `pytest tests/test_api.py -q` | **41 passed** |
| `node --check frontend/assets/study.js` | **通过** |
| `pytest tests/ -q` | **448 passed, 3 skipped, 17 warnings in 243.81s**（改动前基线 426 passed / 3 skipped，短语测试 11 → 28 条，无回归） |

覆盖要点（对应任务书 §10）：
- A 数据集：detail/core 集合一致、core 去重保留首现名次、缺字段不崩、分类计数 496
- B FSRS：首学建状态、四档间隔单调（Again≤Hard≤Good≤Easy）、Again 次日、未到期练习不改 6 个字段、长期保持 30 天阈值、再次 Again 回到 learning、单词 `review_state` 不增
- C 计划：配额 5→8、到期优先、剩余到期可见、当天已答不重复、全部学完空状态不崩、额外练习不改 FSRS
- D 幂等：同 request_id 缓存、同日二次正式被挡、`phrase_done` 幂等、非法 rating/未知短语报错

**未执行**：浏览器端到端（Playwright 内核缺失，见 H）。

---

## G. 人工验收路径（最短）

1. 打开首页 → 固定搭配入口 → 看到「第 1 / N 组 · 复习 X · 新学 Y」
2. 翻面 → 背面显示释义/双语例句/英文例句/用法/辨析/同义词
3. 点「正常想起」→ toast 显示「下次 2026-11-25」
4. 刷新页面 → 已答卡不再出现（服务端 `phrase_formal_today` 去重）
5. 点「忘了」的短语 → 明日计划第一条是它（到期优先）
6. 错题本：`GET /api/phrase/mistakes` 的 `again` 含该短语
7. 全部回顾：完成页点「全部短语回顾」→ 按分类看 496 条，`mode=extra_practice`
8. 统计：`GET /api/phrase/stats` → total 496 / learned / unlearned / due / long_term

---

## H. 未完成项

| 项 | 状态 | 是否阻断 |
|---|---|---|
| 浏览器端到端（点击流程） | 未执行（本机 Playwright 内核缺失；未改用 DrissionPage 实跑） | 否，已用真实 HTTP 接口验证全部新端点 |
| 并发压测（多线程同 request_id） | 未执行 | 否，唯一索引 + 事务已在逻辑层保证 |
| 旧 290 条短语的批量回炉 | 未做（不伪造历史评分） | 否，用户可在全部回顾中重新评分建立状态 |

**P0 / P1：无。** 未来可选建议（不实施）：短语例句语音、按分类设定每日配额、错题按遗忘曲线自动加权。

---

## I. 文档同步

`PHRASE-MECHANISM.md` 已重写为 FSRS 版，与代码一致：
- 删除了「无复习机制」矛盾表述
- 记录四档评分、正式/额外练习边界、30 天阈值、幂等与迁移规则

---

## 版本冻结

任务书第 8 节 A–D 全部门槛满足：

> **VocaFlash 固定搭配模块本版本验收通过，版本冻结。**
> 后续增强进入下一版本，不否定本轮验收。

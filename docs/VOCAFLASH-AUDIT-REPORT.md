# VocaFlash 背单词系统｜审计与升级交付报告（2026-11-23）

> 依据 `VOCAFLASH_AGENT_MASTER_PROMPT.md` 执行。**本报告只写实际发生的事**；未实现项在 §6 明确标注，未执行的测试在 §7 标为「未执行」。

---

## 1. 最终结论

**P0 两项已实施并通过回归；P1 只完成「四档自评」与拼写判定口径统一；多维能力、四层评估、语境测试、幂等键未实现。**

- 词库准入、池统计、实际取词、轮次判断已统一到单一规则源（`app/core/eligibility.py`），不变量 `pool = learned + cross_deck_excluded + new_remaining` 在三个词库全部成立。
- **阈值沿用原产品规则「字母数 ≥4」**（三个字母及以下不学），没有放宽短词准入；本次只修「连字符/撇号词被 `isalpha()` 永久误杀」。
- 正式 FSRS 复习与强化练习已分轨：只有「到期」或「首学」会更新 FSRS 排程，补足卡不再改写 due_date。
- 四档自评（忘记 / 很费力 / 正常 / 轻松）已上线，映射 Again / Hard / Good / Easy。
- 未完成：新词首学「理解确认」、多维能力训练、四层效果评估、语境测试、显式幂等键、正式/强化在前端的分区文案。

---

## 2. 已证实并修复的问题

### P0-1 词池「显示有词却永远选不到」

| 项 | 内容 |
|---|---|
| 现象 | 专升本池 1446、已学 1444，剩 2 个是 `so-called`/`up-to-date`，被 `isalpha()` 永久挡掉 → 新词恒为 0 |
| 根因 | 三套并行口径：SQL `_blocked_cond` 用 `LENGTH>=4`（连字符算 1 个字符）、`_new_words_tiered` 用 Python `isalpha()`、`_cross_deck_learned_cond` 又一套 |
| 改动 | 新增 `app/core/eligibility.py`（唯一规则源）；`db.pool_count / pool_learned_count / new_word_count / new_word_pool / due_count / due_words / learned_words / upcoming_due_count` 全部改为「SQL 粗筛 + eligibility 精筛」；删除 `_new_words_tiered` 里的重复过滤 |
| 结果 | 专升本 pool **1446 → 1445**（`AD`/`ax` 两个 2 字母词按原规则排除），待学新词仍为 **2** 但**现在真的能取到**（`so-called`、`up-to-date`）；中考 2140、四级 1001 与原值一致；`e-mail`、`father-in-law` 等连字符词在中考/四级池内可取 |
| 新增 | `db.pool_breakdown()`：原始/候选/排除原因（empty/too_short/invalid_format/all_caps_acronym）/有效池/已首学/跨库排除/待首学，7 个数字可解释 |

**词形规则**：NFC 规范化 → 只允许「字母片段 + 单个 `-` / `'` / `’`」→ 首尾不能是分隔符、不允许连续分隔符 → 字母数 ≥ 3 → 全大写缩写不进学习池（原因可查）。弯撇号与直撇号等价。

### P0-2 强化练习污染 FSRS 排程

| 项 | 内容 |
|---|---|
| 现象 | 到期不足时用「已学未到期词」补足，这些卡答题仍调用 `srs_review()` → 把未来几天的 due_date 提前改写 |
| 根因 | `answer()` 对每张卡无条件调 FSRS，没有区分「正式到期复习」与「补足练习」 |
| 改动 | `answer()` 计算 `_is_formal = rs is None or due_date <= today`；非正式时**不调用 FSRS**，只保留原调度（due/stability/difficulty 不变），但仍记录本次表现 |
| 事件化 | `session_answers` 新增 `event_type`（first_learn / formal_review / extra_practice / spelling / dictate / legacy）、`is_formal`、`modality` |
| 结果 | 补足卡不再改写 FSRS 时间线；正式复习路径不变（94 条相关测试通过） |

### P1 四档自评

`study.js` 评分行由 3 个（1/3/5）改为 4 个：**忘记了(1) / 很费力(2) / 正常想起(4) / 轻松(5)**，后端 `_rating` 已有映射无需改：1→Again、2→Hard、4→Good、5→Easy。旧数据保留原值，不伪造 Hard。

### P1 拼写判定：三个漏改点补齐

之前只有门禁卡与后端改了严格判定，`dictate()` 仍是 `replace(/[^a-z]/g,"")` 宽松比较。本次统一为严格全等（大小写、连字符、空格都要一致，只去首尾空白）。

---

## 3. 规格冲突处理

| 冲突 | 追溯证据 | 最终采用 |
|---|---|---|
| 「专升本 0 新词 + 50 复习」vs「专升本固定 30/70」 | `level.py:deck_quota` 返回 `(30, 70)`；`study.py` 又把 `_total_target` 压到 50；文档两处写法不一致 | `quota = 30/70`，但**一轮总数固定 50**（用户 2026-11-23 明确「一轮总数 复习50」）→ 实际为「新词 ≤30 + 复习补足到 50」 |
| 词池修复后专升本重新有 41 个新词 | 本次 P0-1 的直接结果 | 保留用户的总数 50 不变；构成变为 30 新 + 20 复习。**如需「纯 50 复习 + 0 新词」，只需把 `study.py` 的专升本 `_total_target` 与 `new_words` 置 0，一行可回退** |
| 任务书 5.2「普通词大小写不应失败」vs 用户要求「全严格」 | 用户 2026-11-23 明确选择「全严格：大小写也要一致」 | **采用用户规则**（`VOCAFLASH_AGENT_MASTER_PROMPT` §2.3：以最新、最明确的用户确认为依据）。`words.accepted_variants` 别名机制未实现，仅保留接口位 |
| 「R = 0.9^(天数/stability)」被当作 FSRS 可提取性 | `db._retrievability` 是项目自己的排序启发式；`py-fsrs 6.3.2` 提供官方 `Scheduler.get_card_retrievability` | 保留为**排序启发式**，文档不再称其为 FSRS 精确 R；改用官方 API 列为待办（未实施） |

---

## 4. 数据库变更

| 变更 | 内容 |
|---|---|
| 迁移方式 | `VocabDB.__init__` 内 `PRAGMA table_info` 检查 + 幂等 `ALTER TABLE`（项目既有做法，无独立 migration 工具） |
| 新增列 | `session_answers.event_type TEXT DEFAULT 'legacy'`、`session_answers.is_formal INTEGER DEFAULT 1`、`session_answers.modality TEXT DEFAULT 'recall'` |
| 新建表 | 无 |
| 旧数据 | 全部标为 `legacy` / `is_formal=1`（历史事实保留，不回填、不伪造） |
| 备份 | 变更前建议复制 `backend/vocabflash.db`（本次实测在副本库演练，生产库首次启动时自动补列） |
| 回滚 | 三列可保留不用（向后兼容）；若必须回滚：`ALTER TABLE session_answers DROP COLUMN ...`（SQLite 3.35+），不影响既有数据 |
| 迁移前后计数 | `review_state` 3415、`session_answers` 9471、`session_cards` 13653、`words` 11809（迁移只加列，行数不变） |

---

## 5. FSRS 正确性

| 项 | 实际值 |
|---|---|
| 依赖 | `fsrs==6.3.2`（`requirements.txt` 写 `fsrs>=6.3`） |
| API | `Scheduler(desired_retention=0.9, learning_steps=(), relearning_steps=(), enable_fuzzing=False)` + `review_card(card, rating, now)` |
| 官方可提取性 | `Scheduler.get_card_retrievability` **存在但未使用**；当前排序用项目自定义启发式（已在文档标注为启发式） |
| 评分映射 | 1→Again / 2→Hard / 4→Good / 5→Easy（`srs._rating`） |
| 正式 vs 强化 | 只有 `rs is None`（首学）或 `due_date <= today`（正式到期）才调用 FSRS；补足卡只记录事件 |
| 序列化 | `Card.from_dict` 重建 stability/difficulty/state/step/due/last_review；`lapses` 仅在「复习态被打回」时 +1 |

---

## 6. 新能力

**已完成**
- 词池可解释统计（`pool_breakdown`，7 个数字 + 排除原因）
- 连字符/撇号词准入（`eligibility.py`）
- 正式复习 / 强化练习分轨（事件类型 + FSRS 保护）
- 四档自评（前端 4 按钮 + 后端映射）
- 拼写判定三处统一严格

**未完成（明确标注，不当作已实现）**
- ❌ 新词首学「理解确认」（选义/cloze）——未实现，新词卡仍是「看卡 → 翻面 → 自评」
- ❌ 多维能力（英文识义 / 听辨 / 语境 / 搭配 / 熟词僻义）——只加了 `modality` 字段，无训练与统计
- ❌ 四层效果评估（L2 延迟保留 / L3 语境迁移 / L4 考试迁移）——只有 L1 即时正确率
- ❌ 语境测试（未见过的例句判断词义）
- ❌ 显式幂等键（现有防护是「会话内已答卡不再出题」+ `update_answer` 替换重学卡，不是事件级 idempotency key）
- ❌ 前端未展示「正式复习 / 强化练习」分区文案（后端已下发 `formal_review` 字段，UI 未消费）
- ❌ `accepted_variants` 词条级别名机制（`e-mail`/`email` 仍按严格规则判定）
- ❌ 未改用 `get_card_retrievability` 官方 API

---

## 7. 测试报告

| 命令 | 结果 |
|---|---|
| `pytest tests/test_eligibility.py -q` | **15 passed**（新增：词形 15 类、池不变量、口径一致性、blocked、连字符进池、3 字母词排除） |
| `pytest tests/test_study.py tests/test_db.py tests/test_sm2.py -q` | **94 passed, 2 skipped** |
| `pytest tests/ -q` | **402 passed, 3 skipped, 17 warnings in 228.03s**（387 原有 + 15 新增词池测试） |
| `node --check frontend/assets/*.js` | 通过 |
| 浏览器端到端 | 复现并修复：门禁空格不可见、提示字母被覆盖、今日统计矛盾（见 §8） |

**未执行**：数据库迁移前后完整性脚本（无独立 migration 工具，靠 `pool_breakdown` 不变量与 387 条回归间接验证）；lint/type check（项目无配置）。

---

## 8. 本次一并修复的运行时缺陷（非任务书条目）

| 现象 | 根因 | 修复 |
|---|---|---|
| 门禁卡 4 个待填格看不见 | `.lb` 下划线被压到 `1px/28%` 白，纯黑上不可见 | `2px/42%` 白 + 提示格琥珀底 |
| 打字时金色提示字母被覆盖 | `bindLetterBox` 整词分支重刷全部格子，含 `.pre` | 跳过 `.pre`（提示字母定死） |
| 「今日已背 0 张」但「今日背了 57 个词」 | `daily_stats` 只在 `finish_session` 落库 | `today_answer_stats()` 实时汇总，`overview`/`calc_streak` 取较大值 |
| 空字母格高度 1px | `<span>` 无内容撑不开 | `min-height:1.55em`（实测 1px → 41.8px） |

---

## 9. 改动文件清单

| 文件 | 改动 |
|---|---|
| `app/core/eligibility.py` | **新增**：唯一准入规则（normalize / classify / is_eligible / letter_count / filter_eligible） |
| `app/db.py` | 新增 `_not_blocked_cond`、`pool_breakdown`、`today_answer_stats`；4 个池统计 + 4 个取词方法统一走 eligibility；`add_answer` 增加事件字段；迁移 3 列 |
| `app/core/study.py` | `_new_words_tiered` 去掉重复过滤；`answer()` FSRS 分轨 + 事件类型；`_card_item` 下发 `formal_review`；`overview`/`calc_streak` 实时校正 |
| `app/routers/stats.py` | `new` 按真实取词口径计数（前期修复，保留） |
| `frontend/assets/study.js` | 四档自评按钮 + 文案；门禁提示字母锁定；默写全盲；严格判定统一 |
| `frontend/assets/app.css` | 四档评分栅格；字母格可见性修复 |
| `tests/test_eligibility.py` | **新增** 14 条测试 |
| `tests/test_study.py` | 严格判定断言、专升本 50 张相关断言同步 |
| `STUDY-MECHANISM.md` | 词池/一轮/四档/分轨/统计口径/边界同步 |
| `UI-REDESIGN-REPORT.md` | 追加 9.1–9.4 运行时修复记录 |

---

## 10. 剩余风险（按优先级）

1. **P1 未完成**：新词首学仍可能「看一眼就自评认识」；没有任何延迟保留 / 语境迁移证据，产品无法声称「掌握」。
2. **专升本一轮构成变化**：词池修复后由「0 新 + 50 复习」变为「≤30 新 + 复习补足 50」。用户若坚持纯复习，需一行配置回退。
3. **拼写严格规则与英语常识冲突**：`English` 打成 `english` 判错。这是用户明确要求，但与任务书 5.2 相反，且对专有名词体验不佳。
4. **无事件级幂等键**：双击/重试的防护依赖「会话内已答卡不再出题」，跨标签页同时答题仍可能产生两条记录（未验证实际发生，标为风险）。
5. **`_retrievability` 是启发式**：排序可用，但文档不得称为 FSRS 精确可回忆度。
6. **池统计性能**：`pool_count` 等改为拉全池做 Python 过滤（约 1500–2300 行），单次 ms 级；未做缓存，若未来词库到 10 万级需改 SQL 侧函数或物化列。

---

## 11. 人工验收步骤（最短路径）

1. 启动后端（`uvicorn app.main:app --port 8301`），确认首次启动自动补齐 3 个新列。
2. 调 `GET /api/stats/due?deck=zhuanshengben`：`new` 应为 **41**（原 2），`new_daily=30 / review_daily=70`。
3. 打开 `/study?deck=zhuanshengben` → 开始：一轮 **50 张**，构成应为「新词 + 复习」，不再是 0 新词。
4. 任取一张新词卡，翻面后评分行应有 **4 个按钮**（忘记/很费力/正常/轻松）。
5. 门禁卡：打字时金色提示字母保持不变；4 个待填格下划线清晰可见。
6. 50 张答完 → 自动进入全盲默写（无提示字母）。
7. 打开背单词总览：`今日已背 N 张` 与 `今日背了 N 个词` 不再矛盾。
8. 池一致性自查：`python -c "from app.db import VocabDB; db=VocabDB('vocabflash.db'); print(db.pool_breakdown(db._deck_id('zhuanshengben')))"` → `pool == learned + cross_deck_excluded + new_remaining`。

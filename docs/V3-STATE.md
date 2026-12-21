# V3 升级 · 执行状态（V3-STATE）

> 任务依据：`D:\Hermes\attachments\pasted_content_2026-12-01_02-38-49-878_c59fb3.txt`（V3 MASTER PROMPT）
> 最后更新：2026-12-01

## 阶段 A · 只读审计 ✅（见 V3-AUDIT.md）

- 模块关系图、数据流、问题清单、风险清单已产出。
- 关键实测：mastered 71 处引用、配额两处来源（`deck_quota 30/70` vs `_total_target=50`）、
  `session_answers` 无客观行为列（仅 quality/response_time/spelling）、迁移为「PRAGMA table_info + 守卫 ALTER」模式、测试基线 453 passed。

## 阶段 B · P0 修复 ✅ 完成

| # | 任务 | 状态 |
|---|---|---|
| B1 | 掌握状态机（LEARNING/CONSOLIDATING/LONG_TERM/RELEARNING，与 FSRS 分离） | ✅ 实现+6 测试；生产库已迁移（2715 long_term/legacy，队列行为不变） |
| B2 | 评分校准：客观行为列（first_try/attempts/saw_answer/hints）+ 前端上报 | ✅ 实现+3 测试；门禁卡前端已上报 |
| B3 | 配额唯一配置源（`app/core/plans.py`，数值不动） | ✅ 实现+4 测试；level.py/study.py 已改读唯一源 |

回归：`test_study+test_db+test_api` 120 passed / 2 skipped；B 组新测试 13 passed。

### 追加修复：老词回访卡（2026-12-01 用户反馈「最开始的单词迟迟不出现」）

- 实测确认：中考 965 个词「已掌握且 30 天没看过」，专升本 860 个；今日 70 张复习卡里 **0 张来自 30 天前** —— 最早学的词被 `due_words`（排除 mastered）永久挡在队列外。
- 修复：每轮复习配额预留 15%（≥3 张）给 `stale_words`（按 last_review 升序、≥21 天没看过、含已掌握），**均匀铺进复习块**（每 ~6 张一张，不是堆在末尾），前端显示金色「回访 · 老词抽查」徽章。
- 回访卡按**正式复习**处理（`is_recall` 标记 → `_is_formal=True`）：答错 → `relearning` 并回到正常队列；答对 → FSRS 正常更新。
- 实测（专升本 50 张）：回访 8 张，位于位置 0/6/12/18/24/30/36/42，全部为 2026-08-19 最早学的词；中考 100 张：回访 12 张。
- 测试：`tests/test_v3_recall.py` 4 项（选取顺序/入队位置/正式复习/答错降级）全部通过。

## 数据真实性修复（2026-12-03）——含一次自我更正

**第一次判断（错误）**：把 26 天「完全相同」的 daily_stats 行当成伪造数据，移出统计。
**真实原因**：那些天确有作答（逐卡记录可查，如 09-29 = 179 张、09-23 = 202 张），
错的是**统计层**：重复结算 / 把会话计划数写进每日统计，导致多天出现同一组数字。

最终处理（以逐卡 `session_answers` 为唯一真值）：
1. 全库备份 `vocabflash.db.bak-20261203-151529`、`daily_stats_historical_backup`
2. `daily_stats` 按逐卡记录**整表重算**，新增 `source` 列：`answers`（97 天，可逐日核对）/ `legacy`（3 天：08-13、10-23、11-06，无逐卡记录，如实标注不可验证）
3. 8833 条旧记录缺 `answered_at` → 按所属会话开始时间补齐（inferred，已写进报告）
4. 根因修复：`daily_settlements(session_id,date)` 台账 + 结算只写增量（重复结算=0，续学补答不漏）
5. 今日口径改为**逐卡记录优先**（不再 max(统计,实时) 掩盖虚高）
6. 新增 `app/core/audit.py` + `scripts/audit_data.py` 只读审计（A1 内部一致性 / A2 重复行 / A3 逐卡对账 / A4 未结算会话 / A5 掌握状态 / A6 负数），生产库实测 **error=0 warn=0**
7. 新增测试：`test_v3_audit.py`（4 项，含篡改检出）、`test_v3_stats_truth.py`（2 项：结算幂等、统计=逐卡）

最终数字：**累计 100 天 · 10949 张卡（新词 3545 + 复习 7404）· 日均 109 张**
（其中 97 天可与逐卡记录逐日对账；3 天 legacy 仅 162 张）

## 阶段 C–F · 已完成（2026-12-05）

| 阶段 | 内容 | 状态 |
|---|---|---|
| C | 四维能力模型（ability_events / word_ability + 训练生成 + 服务端判分 + /ability 页面） | ✅ |
| D | 24H/7D/30D 延迟验证（delayed_tests，首次学会自动排期；未测不计分母）+ 薄弱词查询 | ✅（30D 尚无实测样本） |
| E | 阅读迁移（真实浙江专升本真题 103 篇阅读、2000+ 题，服务端判分） | ✅（解析缺失，未编造） |
| F | 能力面板 `/ability`（四维成绩、延迟保持率、待测列表、训练、阅读） | ✅ |
| G | 测试：`test_v3_ability.py` 6 项 + 全量回归（见 V3-ABILITY-REPORT.md） | ✅ |

详细交付：`V3-ABILITY-REPORT.md`。

> 数据更正（2026-12-05）：严格口径 7/21 天保持率此前误报 n=235/193，实际为 **n=13 / n=0（insufficient）**；原因是 formal_review 标记从 2026-12-05 才开始写入。宽口径样本 2156/435 仅供参考，不能当长期保持率。

## 阶段 G 之外仍未做

- 阅读解析（真题数据无解析，不编造）
- 30 天窗口真实样本积累
- 能力薄弱词与抽词引擎的联动（recall 弱 → 提高回访频率）

## 硬约束（全程遵守）

1. 不改动任何用户既定配额数值（30/70、50/100）
2. 不删词库、不清学习记录、不篡改 FSRS 历史（stability/difficulty/reps/lapses）
3. 所有 DB 变更走守卫式迁移（PRAGMA table_info → ALTER），可重复执行
4. 每个状态转换必须有单元测试
5. 不引入第三方算法/付费 API

# PHASE4C-1-PREFLIGHT-REPORT.md — 身份模型迁移预检（只读）

日期：2026-11-04　　项目根：`D:\VocaFlash-完整可运行版-20260906\VocaFlash`
**本轮未执行任何迁移、未修改任何数据库、未修改 `backend/app/`。**
数据源：4B′ 副本 `migrations/_work/vocabflash.copy.db`（只读 `mode=ro` 打开）。

---

## 1. 现场重新核验（不采信历史报告）

**副本库指纹**：14,233,600 B / sha256 `bdb51bef0de8…` / WAL 0 B（02 独立复算一致）。生产库主文件 `33818bc2…` 未变。

| 对象 | 行数 | 主键 | 外键 | 说明 |
|---|---|---|---|---|
| `words` | **11,809** | `id` | 无 | id 范围 32925–44733 |
| `lexemes` | 5,907 | `lexeme_key`（TEXT） | 无 | **没有整数 lexeme_id** |
| `word_lexeme` | 11,809 | `word_id`（= words.id） | → `lexemes.lexeme_key` | 列名与语义错位 |
| `senses` | 11,809 | `sense_id` | 无 | `word_id` = words.id |
| `sense_evidence` | 0 | `id` | → senses | 空表 |
| `assets` | **1** | `asset_id` | → senses | **是我 4B′ 测试留下的 1 条 `ASSET-W*-CARD`** |
| `assets_card` | 1 | `asset_id` | → assets | 同上 |
| `assets_real_photo` / `assets_ai` | 0 / 0 | — | → assets | 空表 |
| `asset_ingest_log` | 1 | `id` | 无 | 同上测试流水 |
| `migration_meta` | 1 | `version` | 无 | `PHASE-4B-PRIME-1` |

`PRAGMA user_version = 1`；`PRAGMA foreign_key_check` **0 违规**；触发器 3 个：`trg_real_photo_guard` / `trg_card_guard` / `trg_ai_guard`。

### 1.1 关键判定（全部实读，非设计表）

| # | 问题 | 实测结论 |
|---|---|---|
| 1 | `lexemes` 是否有独立整数 `lexeme_id` | ❌ **没有**。PK 是 TEXT `lexeme_key` |
| 2 | `lexeme_key` 实际含义 | 归一化拼写本身（`lexeme_key == normalized`，样例 `africa/africa`） |
| 3 | `word_lexeme.word_id` 是否仍对应 `words.id` | ✅ **是**，范围 32925–44733 与 words.id 完全相同 |
| 4 | `senses.word_id` 是词形身份还是记录身份 | ❌ **记录身份**：11,809 行全部能 join 到 `words.id` |
| 5 | `SENSE-W<words.id>-1` 数量 | **11,809 / 11,809（100%）**，即全部 sense_id 都由 words.id 派生 |
| 6 | 归一化是否全入口一致 | 代码中 46 处 `strip().lower()` 形态；SQL 侧 `lower(trim())` 与 Python 复算**逐行 0 差异**（因全库 ASCII） |

> **结论**：4B′ 的三张表（`lexemes`/`word_lexeme`/`senses`）与 B 方案**结构性不符**，必须重建（见 `PHASE4C-1-MIGRATION-DESIGN.md` §9），不能 ALTER 修补。

## 2. 归一化算法审计

### 2.1 漏斗（实测）
| 阶段 | 数量 |
|---|---|
| 原始记录 | 11,809 |
| 原始拼写去重 | **5,922** |
| 去首尾空白后 | 5,922（**0 行受影响**） |
| `lower+trim` 归一后 | **5,907**（= 库内 lexemes 行数） |
| 再加 NFKC | 5,907（**无变化**，全库非 ASCII 字符 = 0） |

差额 `5,922 − 5,907 = 15`，与下述 15 组大小写碰撞**精确对上**。

### 2.2 聚合分布
| 一词形对应记录数 | 词形个数 | 记录数 |
|---|---|---|
| 1 条 | 2,112 | 2,112 |
| 2 条 | 1,688 | 3,376 |
| 3 条 | 2,107 | 6,321 |
| 合计 | **5,907** | **11,809** ✓ |

跨 deck 词形 **3,795**（1,688+2,107）。

> **口径更正**：4B′ 报告写的「3,787 个词跨 deck 重复」是**按原始拼写**统计的结果；按**归一化词形**应为 **3,795**。两者差 8，正是大小写折叠带来的。本报告以 3,795 为准。

### 2.3 字符集现状（决定规则边界）
| 项 | 实测 |
|---|---|
| 内部空格 | **0** |
| 连续空格 | 0 |
| 首尾空白 | 0 |
| ASCII 连字符 `-` | 37 条 / 29 个拼写 |
| en/em dash | 0 |
| 直撇号 `'` | **2 条**（`o'clock`） |
| 弯撇号 `’` | 0 |
| 非 ASCII 字符 | **0** |
| NFKC 会改变的词 | 0 |
| 含标点 / 数字 | 0 / 0 |
| 词长 | 1–16 |
| 首字母大写拼写 | 116 个（103 个无小写同形） |
| 全大写拼写 | 12 个（AD, AIDS, CD, DVD, FALSE, OK, PM, TRUE, TV, UK, UN, VCD） |

### 2.4 碰撞分类（15 组大小写折叠）
| 类型 | 组数 | 例子 | 处置 |
|---|---|---|---|
| 源数据噪声（首字母/全大写） | 12 | `Baby/baby`、`TRUE/true`、`Wheel/wheel` | 可安全折叠 |
| 边界 | 1 | `God/god` | 折叠 + 标 `has_proper_noun` |
| **真同形异义** | **3** | `May/may`（五月 vs 情态动词）、`AD/ad`（公元 vs 广告）、`Pacific/pacific`（太平洋的 vs 和平的） | **必须靠义项层区分，word_id 层会误合并** |

### 2.5 反向缺口：该合未合（3 组）
| 词形 | 变体 | 释义 | 现状 |
|---|---|---|---|
| worldwide（3 条） | `world-wide`（1 条, id 43830） | 遍及全球的 | 拆成 2 个 word_id |
| goodbye（2 条） | `good-bye`（1 条, id 35067） | 再见 | 拆成 2 个 word_id |
| hardworking（3 条） | `hard-working`（1 条, id 36951） | 勤劳的 | 拆成 2 个 word_id |

若合并，词形数应为 5,904。**本轮不合并、不改规则**——按 02 建议以 `lexeme_variants` 显式表达，而不是靠字符串折叠自动合并（否则会误伤 `March/march`）。

### 2.6 规则层的真实风险（现状 0 命中，但未来会炸）
1. **SQLite `lower()` 仅 ASCII、无 NFKC**：今天 0 差异纯属数据全 ASCII 的巧合；一旦引入 `é/İ/ß` 或连字 `ﬁ`，SQL 与 Python 算出的 key 会分叉。
2. **撇号未归一**：弯撇号 `’` 进入新词源，`o'clock` 会裂成两个 word_id。
3. **内部多空格不折叠**（`trim` 只去首尾）。
4. **en dash `–` 与连字符 `-` 不同 key**。

→ 归一化必须**移出 SQL**，固化为应用层单一函数 + `norm_version`。

## 3. 四层身份模型落地方案（摘要，详见 MIGRATION-DESIGN）

| 层 | 目标 | 现状差距 |
|---|---|---|
| L1 `word_id` | `lexemes.lexeme_id INTEGER PK` | 现为 TEXT PK，无整数身份 |
| L2 `record_id` | `words.id`（不可变） | 已满足，只需在 `word_lexeme` 正名 |
| L3 `sense_id` | `W{lexeme:06d}-S{seq:02d}` | 现 100% 由 words.id 派生，**违反硬性规则 4** |
| L4 `asset_id` | 独立分配 | 结构已有，语义随 L3 切换 |

补充字段（02 提出，采纳）：`display_form`、`lang`、`norm_version`、`has_proper_noun`、`first_record_id`，以及 `lexeme_variants(variant, lexeme_id, variant_type, evidence_status)`。

## 4. 历史数据迁移映射规则（摘要）

1. **记录 → 词形**：`record_id = words.id`，`word_id` 由 `lower(trim(word))` 查 `lexemes`；一条记录**恰好一条**映射（`record_id` 作主键强制）。
2. **历史义项 → 新 sense**：每条 `words` 记录生成**独立** sense（`sense_seq` 在词形内按 `(deck_id, record_id)` 升序编号），`origin='legacy_per_record'`、`identity_status='UNKNOWN'`。
3. **sense_records**：首版每 sense 一行 `relation='source'`，共 11,809 行。
4. **UNKNOWN 规则**：全部历史义项一律 `identity_status='UNKNOWN'`（不自动判定合并），含 §2.4 的 3 组同形异义。
5. **冲突处理**：词形与记录一对多不视为冲突；同一 `(word_id, sense_seq)` 重复即中止。
6. **幂等**：`mapping_checksum = sha256(sorted("record_id:word_id:sense_id"))`，重跑比对，不一致中止。
7. **事务**：`BEGIN IMMEDIATE` 单事务；失败 `ROLLBACK`。
8. **恢复**：`sqlite3.backup()` 双备份（`copy-pre4c1.db` / `copy-base.db`）+ `legacy_id_map` 全量映射用于对账。

**为什么不用 RANK()**：`RANK()` 依赖查询计划与输入序，重跑可能漂移；改用"按 `normalized` 二进制升序一次插入 + 词形内按 `(deck_id, record_id)` 编号 + checksum 校验"。

## 5. 数据完整性验收指标

| 指标 | 预期 | 本轮能否验证 |
|---|---|---|
| 历史 words 记录数 | 11,809 | ✅ 已验（11,809） |
| 历史 words.id 集合 | 完全一致 | ⏳ 迁移后验 |
| 每条记录恰好一条词形映射 | 0 例外 | ⏳ |
| lexemes 词形唯一 | 0 重复 | ✅ 现表已 UNIQUE（5,907） |
| sense_id 独立性 | `^W\d{6}-S\d{2}$` | ⏳（现 100% 不合格） |
| sense_records 无孤立 | 0 | ⏳（表不存在） |
| 外键完整性 | 0 违规 | ✅ 现 0 |
| 类型守卫触发器 | 3 个有效 | ✅ 3 个存在 |
| 历史图片路径 | 完全不变 | **BLOCKED**（原写「可静态论证」被 06 判为假阳性；须迁移后逐行哈希比对） |
| 原有业务数据 | 不修改 | **BLOCKED**（原写「结构上不触碰」属推断；须对 26 张旧表做行数 + 内容哈希比对） |
| 重复执行 | 幂等 | ⏳ 需实际重跑 |
| 失败恢复 | 可完整回滚 | ⏳ 需故障注入 |

**无法在本轮验证的一律标 `BLOCKED`，不写 PASS。**

## 5.1 本轮自纠（审查推翻我的结论）

| # | 我原来的说法 | 实际 | 修正 |
|---|---|---|---|
| 1 | 「3,787 个词跨 deck 重复」 | 归一化后 **3,795**；3,787 是按原始拼写统计 | §2.2 已钉死双口径 |
| 2 | 「资产 5 表结构可保留」 | **不成立**：`UNIQUE(sha256)` 阻断同图多词（实测 1,879 组重复、最大 122 张同图） | 改为 `asset_file` 去重表 + `UNIQUE(sense_id, sha256)` |
| 3 | `senses.part_of_speech` 留空无害 | **是数据损失**：11,515/11,809 条 meaning 带词性前缀，回填后全为空 | 4C′-1 增加 POS 解析回填 |
| 4 | `migrate_4b.py` 对副本安全 | **有删库风险**：`--dst` 指向源库时会先 `os.remove` 再复制 | **已修**：加 dst≠src + 源存在 + 同一文件校验；实测两条错误路径均被拒（exit 1），生产库 sha256 未变 |
| 5 | 4B′ 副本干净 | 含 1 条 PASS+verified 但文件不存在的幽灵资产（我 4B′ 测试产物） | 记录在案；4C′-1 步骤 10 清除（本轮按禁令未动副本） |

### 5.2 图片重复数的权威口径（全量哈希）
10,399 个文件 → **4,617 种唯一内容** → **1,879 个重复组**，涉及 **7,661 个文件**，最大一组 **122 张同图**。
（08 报告提到的「109 组」疑为局部口径；本报告以全量 sha256 扫描为准。）

## 6. 风险清单

| # | 风险 | 等级 | 处置 |
|---|---|---|---|
| R1 | 3 组真同形异义（may/AD/pacific）在 L1 被强制合并 | 高 | 义项层拆分 + `has_proper_noun`；是否拆 word_id **待 01 裁定** |
| R2 | 3 组正字法变体被拆成 2 个 word_id | 中 | 建 `lexeme_variants` 显式绑定，不做自动折叠 |
| R3 | SQL 归一化与 Python 不一致（非 ASCII 场景） | 高 | 归一化移入应用层 + `norm_version` |
| R4 | `foreign_keys` 默认 0，rename 期间外键可能被绕过 | 高 | 迁移事务内显式开关 + 结束前 `foreign_key_check` |
| R5 | 4B′ 遗留 1 条测试资产妨碍 assets 重建 | 低 | 迁移步骤 10 显式清除并记录 |
| R6 | 未来多语种 deck 会让 `a`/`i` 等单字符词跨语种碰撞 | 中 | `lang` 进入词形唯一键（`normalized+lang`） |
| R7 | 3,787 vs 3,795 口径差异被后续脚本误用 | 低 | 本报告 §2.2 已钉死口径 |

## 7. Agent 独立审查（真实 profile 调用）

| Agent | task_id | 结论 | 关键发现 |
|---|---|---|---|
| 02 Lexicon Analyst | `4C1-REVIEW-02` | **FAIL**（V1/V2/V6 PASS，V3/V4 FAIL，V5 PASS/BLOCKED） | 3 组真同形异义被误合并；3 组正字法变体被误拆；规则不可留在 SQL 层；建议补 `display_form/lang/norm_version/lexeme_variants`；纠正 3,787→3,795 |
| 06 Visual Auditor | `4C1-REVIEW-06` | **FAIL**（副本盘点 PASS；4C′-1 验收 BLOCKED；验收表充分性 FAIL） | ① `part_of_speech` 空 11,809/11,809，而 11,515 条 meaning 带词性 → **4B′ 隐性数据损失**；② 副本含 1 条 PASS+verified 但文件不存在的幽灵资产；③ `migrate_4b.py` 无 dst≠src 防呆、备份前先 os.remove(dst) → 误用会删生产库；④ 我 §5 有两项把「结构论证」写成可 PASS，必须撤销 |
| 08 Asset Engineer | `4C1-REVIEW-08` | **FAIL**（2 FAIL / 3 BLOCKED） | ① 我「资产 5 表可原样保留」的结论**不成立**：`UNIQUE(sha256)` 与「同图服务多词」不可共存；② `assets` 与 `asset_ingest_log` 幂等口径互相矛盾；③ `asset_id` 三套方言；④ 缺「非 PASS 不得入库」的 DB 级约束；⑤ `id_registry` 缺失会让 4D 一开工就 BLOCKED |

> `SUBMITTED ≠ ACCEPTED`。02 的 FAIL 我**接受并已据此修订设计**（见 MIGRATION-DESIGN §2、§4、§8）；06/08 的结论见上表与附录。

## 8. BLOCKED 与待裁定

| # | 事项 | 归属 |
|---|---|---|
| B1 | 3 组同形异义（may/AD/pacific）是否在 L1 拆成独立 word_id | **待你裁定**（影响 `lexemes` 基数 5,907 → 5,910） |
| B2 | 3 组正字法变体（world-wide 等）是否合并；本报告建议**不合并**，用 `lexeme_variants` 表达 | 待你裁定 |
| B3 | 是否引入 `lang` 到词形唯一键 | 待你裁定（当前单语可延后） |
| B4 | 实际迁移与回滚验证 | **BLOCKED**（本轮禁止执行迁移） |
| B5 | 4B′ 副本中 1 条测试资产的清理 | 随迁移执行 |
| B6 | 生产库迁移 | BLOCKED（未授权） |

## 9. 下一阶段执行建议

1. 先裁定 B1–B3（三项都影响 `lexemes` 基数和唯一键）。
2. 按 `PHASE4C-1-MIGRATION-DESIGN.md` 在**新建副本**上执行 4C′-1（不动 4B′ 副本，便于对照）。
3. 跑 §5 全部指标 + T1–T12 测试矩阵，输出 `PHASE4C-1-RESULT.md`。
4. 通过后才申请生产迁移（生产前 `git tag pre-4c-migration`，已有基线 `fd209fe`）。

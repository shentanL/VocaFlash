# PHASE4C-1-V3-CHANGELOG.md — V2 → V3 变更记录

日期：2026-11-04　　基线：`PHASE4C-1-MIGRATION-DESIGN.md`（V2） → `PHASE4C-1-MIGRATION-DESIGN-V3.md`
Git 基线：`fd209fe`（pre-4C baseline）、`8bdb8ea`（4C-1 预检与设计）。本轮**未 reset、未 force push、未连远程、未删任何已跟踪文件**。

---

## A. 三项人工裁定（V3 落文，不可再讨论）

| 裁定 | V2 状态 | V3 落文位置 |
|---|---|---|
| ① 同形异义共用 `word_id`（May/AD/Pacific），义项分开 | V2 把它列为"待 01 裁定" | §0 裁定 1、§1.1、§8 V5 |
| ② 正字法变体不折叠，各自独立 word_id + `lexeme_variants` | V2 只有单列 `variant TEXT`，且只说"建议不合并" | §0 裁定 2、§1.5 |
| ③ `UNIQUE(normalized, lang)`，`lang` 显式 `'en'` | V2 已写 `UNIQUE(normalized, lang)`，但 `lang` 有 DEFAULT 'en' 且未禁止隐式推断 | §0 裁定 3、§1.1（NOT NULL，无默认） |

---

## B. 设计缺陷修复（V3 相对 V2 的实际改动）

### B1. 两层 staging（**V2 的真 bug**）
- **V2 问题**：§3 第 1 步把 Python 侧 `_stage_norm` 的 **11,809 行**直接 `INSERT INTO lexemes_v2`，而该表唯一键是 `(normalized, lang)`、只有 **5,907** 个不同值 → **执行必然触发 UNIQUE 约束失败**。
- **V3 修复**：拆两层 —— `_stage_record`（11,809 行，逐记录）+ `_stage_lexeme`（5,907 行，按 `(normalized,lang)` 聚合）。
- 聚合规则钉死：`first_record_id = MIN(record_id)`；`display_form` 取该记录的 `words.word`（**不是 `MIN(word)`**）；`has_proper_noun = MAX(evidence)`。
- 实测：Layer1 11,809 / Layer2 5,907 / 唯一键冲突 0 / `display_form` 与 `first_record_id` 不一致 0 / 输入逆序 checksum 完全相同。

### B2. `lexeme_variants` 重构
- V2：`variant TEXT PK, lexeme_id, variant_type, evidence_status` —— 单边挂靠，无法表达"两个独立 lexeme 之间的关系"，也没约束语言一致。
- V3：`(variant_lexeme_id, canonical_lexeme_id)` 复合主键 + `CHECK (variant <> canonical)` + `trg_variant_same_lang` 触发器（同语言），默认 `evidence_status='inferred'`。

### B3. 外键与 rename（**V2 的方案在 SQLite 3.53 下是错的**）
- V2：§4 写"事务内 `PRAGMA foreign_keys=OFF` 仅限本事务"，并依赖 rename 自动改写外键。
- 实测（`migrations/fk_rename_lab.py`，SQLite 3.53.1）：
  - **事务内 `PRAGMA foreign_keys=OFF` 是 no-op**（事务前 1 / 事务中 1 / 事务后 1）。
  - rename 父表（legacy_alter_table 默认 OFF）会**自动改写**子表外键 → 指向 `senses_4b_tmp`。
  - **`foreign_key_check` 竟然仍为 0 违规**（旧表还在），即**通过检查但引用错表**——这是最危险的一条。
  - `legacy_alter_table=ON` 时不改写，反而产生 2 条悬挂违规。
- V3 修复：`PRAGMA foreign_keys=OFF` 移到 **BEGIN 之前**；**重建每一张以 `senses` 为父表的子表**；提交后逐表断言 `foreign_key_list(child).table == 'senses'`（新增验收指标 **V8**）。

### B4. POS 数据损失
- V2：`part_of_speech` 留空（4B′ 回填即如此），未定义解析。
- 实测：**11,491/11,809（97.3%）** 的 `meaning` 带首个 POS；**4,314 条（36.5%）含 ≥2 种 POS**；318 条无 leading POS（`neg.` / `indefinite article.` / `n&v.`）。
- V3 修复：`definition_full` 原文逐字保留 + `pos_tags`（JSON 全量）+ `part_of_speech`（首个）+ `parse_status`；**不自动拆分**多 POS 记录（避免与"不自动拆分历史义项"冲突）。

### B5. 资产体系（采纳 08 审查）
- V2：`UNIQUE(sha256)` 全局唯一 + 无 `asset_file` 表。
- V3：`asset_file(sha256 PK)` 内容去重 + `assets UNIQUE(sense_id, sha256, version)`；`asset_ingest_log` 增加 `asset_id` FK，口径与 assets 对齐；新增 `trg_assets_must_pass`（非 PASS+verified 拒收）。
- 依据：全量哈希实测 10,399 文件 → 4,617 种内容 / 1,879 组重复 / 最大 122 张同图；全局 SHA 唯一与"同图服务多词"不可共存。

### B6. ID 格式
- V2：`W%06d`、`^W\d{6}-S\d{2}$`（把 6/2 位当固定长度）。
- V3：明确为**最小填充宽度**；正则 `^W\d{6,}-S\d{2,}$`；`legacy_id_map` 快照 + 两个 checksum 永久可审计；重跑走"校验模式"。

### B7. 验收表修正
- V2 §5 有两项被 06 判为**假阳性 PASS**：`历史图片路径`（"可静态论证"）、`原有业务数据`（"结构上不触碰"）→ V3 全部降级为 ⏳/BLOCKED（V11、V12）。
- 新增 V8（外键目标表断言）、V15（PRAGMA 时序），POS 指标 V7。

### B8. 事务顺序
- V2：备份→`BEGIN IMMEDIATE`→…→rename→COMMIT，并在同一事务里用 `PRAGMA foreign_keys=OFF`。
- V3：备份→**FOREIGN KEYS OFF（事务外）**→BEGIN→DDL→staging→写入→**资产子表重建**→检查→写 meta→COMMIT→**FK ON + 断言**→逐表 FK 目标断言→checksum 比对。**提交后不得再做任何声称属于本次原子迁移的结构变更或清理。**

---

## C. 本轮新增的证据材料

| 文件 | 内容 |
|---|---|
| `migrations/fk_rename_lab.py` | 5 组 SQLite rename/FK 实验脚本（独立临时库） |
| `migrations/_work/fklab/fklab_result.json` | 实验实测输出（E1–E5） |
| `migrations/_work/staging_dryrun_v3.json` | 两层 staging dry-run 结果 |
| `migrations/_work/pos_audit.json` | POS 审计明细与样例 |

---

## D. 未改动项 / 保留现状

- `backend/app/**`：本轮**零改动**（`git log fd209fe..HEAD -- backend/app` 计数 0）。
- 生产库 `33818bc2…`、4B′ 副本 `bdb51bef…`：未修改。
- `migrations/migrate_4b.py`：上一轮已加 `dst≠src` 防呆（commit `8bdb8ea`），本轮**不再改动**。
- `backend/app/data/translate_sentences.full-913.bak.json`：按指示**保留现状**，仅列为待人工决定项（未被新 `.gitignore` 规则覆盖，仍被跟踪）。
- 幽灵资产：**本轮不清理**（禁令），处置方案写入 V3 §7，需单独授权。


---

## E. V3 → V3.2 修订（三份独立审查后）

三份审查（02 / 06 / 08）**全部判 FAIL**，共提出 20+ 条问题。V3.2 逐条处置，记录在 V3 §11 表内。主要变化：

| 类别 | V3.1 | V3.2 |
|---|---|---|
| 资产唯一键 | 两个互相矛盾的键 | 统一 `UNIQUE(sense_id, asset_type, version)`；删 `assets.word_id`、`source_type` |
| 候选资产 | 无落点，PASS 门禁形成死循环 | 新增 `asset_candidates`（04/05 写、06 审、08 只读） |
| PASS 门禁 | `NOT (...)`，NULL 可绕过、UPDATE 可降级 | `IS NOT` + `BEFORE UPDATE OF …` 防降级 + `verdict_by` 非空 |
| 幂等 | log 与 assets 不同维 | 同维 `(task, sense, type, sha, version)` + `result` 列 + 同事务 |
| 文件层 | `asset_file` 单路径、缺 `file_format` | 拆 `asset_file_path`，补 `file_format` |
| 外键/rename | 单因子归因，顺序会复现 E4 | 2×2 因子实测 + 正确顺序 + 触发器/索引/序列副作用处置 |
| 事务 | 判定在 COMMIT 后 | 全部判定移入事务内；FK OFF 在 BEGIN 前 |
| 名称冲突 | 未处理 4B′ 同名表/索引 | §4.0 冲突预检：先改 `*_4b_tmp`、存触发器 DDL、先删同名索引 |
| 映射 | 缺 `legacy_id_map` DDL、meta 缺列 | 补齐 DDL 与 `migration_meta` 列 |
| 值级 remap | 未定义 | §4 步骤 9 明确旧 sense_id → 新 sense_id |
| POS | 数字不可复现 | 口径钉死，**勘误 11,491/4,314 → 11,629/4,331** |
| 幽灵资产 | "不属本轮"与流程矛盾 | §7 两方案 + 授权前置 |
| 验收 | 26 表无名单、备份未实测 | §8 附录 A 名单；备份与 SIGKILL 实测 |

**新增实验**：`migrations/fk_rename_lab_v2.py`（2×2 因子、触发器/索引/序列副作用、DROP 后 RENAME 报错、值级悬挂、正确顺序、SIGKILL、备份还原）→ `_work/fklab_v2/result.json`。

**仍开放**：幽灵资产授权、停机窗口、多 POS 是否拆分、`assets_full` 视图是否建。

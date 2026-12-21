# PHASE4C-1-MIGRATION-DESIGN-V3.4.md — 四层身份模型迁移设计 V3.4

日期：2026-11-04　　项目根：`D:\VocaFlash-完整可运行版-20260906\VocaFlash`
**性质：设计稿。本轮未迁移、未改生产库、未改 4B′ 副本、未改 `backend/app/`、未停生产应用。**
基线：V3.3（`PHASE4C-1-MIGRATION-DESIGN-V3.md`）+ 本轮六项人工裁定（B1–B6）。
**V3.4 取代 V3.3 的 §1.1、§1.5、§1.6、§7、§10；其余章节（§2 staging、§3 实验结论、§4 事务顺序、§5 POS、§6 ID、§8 验收、§9 测试）继续有效。**

---

## 0. 本轮六项裁定（正式，不可再讨论）

| # | 裁定 | 落文 |
|---|---|---|
| B1 | **SQLite 为唯一权威身份登记源**；`lexemes.registry_status` ∈ {provisional, registered}；01 独占审批权；审计表 `id_registry_events` append-only；不再维护 `_state/id_registry.json` 作为第二身份源 | §1、§2 |
| B2 | **幽灵资产方案 B**：保留证据、重映射 sense、隔离并标 `UNVERIFIABLE`；仅限 `ASSET-W32925-01-CARD`；不伪造 `asset_file`；不进 `assets` | §4 |
| B3 | **生产迁移必须停写**（uvicorn + 全部写入者 + checkpoint + 备份校验）；**本轮不授权停机**；先做副本演练 | §5 |
| B4 | 多 POS **不自动拆分**；`definition_full` 逐字、`pos_tags` 全量、`part_of_speech` 首标签、`parse_status` 标记 | §6（沿用 V3.3 §5，数字不变） |
| B5 | 建**只读视图** `assets_full`（assets⋈senses⋈lexemes），不向 assets 加冗余 word_id | §3 |
| B6 | `lexeme_variants` **数据库级环检测**（INSERT + UPDATE），同语言、禁自关联、禁间接环 | §3 |

---

## 1. 身份登记：`lexemes` + 审计事件（B1）

```sql
CREATE TABLE lexemes (
  lexeme_id       INTEGER PRIMARY KEY AUTOINCREMENT,      -- word_id
  normalized      TEXT NOT NULL,
  lang            TEXT NOT NULL,                          -- 裁定 3：显式 'en'
  display_form    TEXT NOT NULL,
  first_record_id INTEGER NOT NULL,
  has_proper_noun INTEGER NOT NULL DEFAULT 0,
  norm_version    TEXT NOT NULL,
  registry_status TEXT NOT NULL DEFAULT 'provisional'
                  CHECK (registry_status IN ('provisional','registered')),
  registered_at   TEXT,
  first_seen      TEXT NOT NULL,
  UNIQUE(normalized, lang)
);
```
- **历史词形**：迁移时直接写 `registry_status='registered'`、`registered_at=<迁移时刻>`，并在同一事务内为 5,907 个词形各写 1 条 `action='register'` 事件（actor=`orchestrator`，task_id=`4C1-MIGRATION`）。
- **未来新词形**：默认 `provisional`；只有 01 可经 `registry_ctx` + UPDATE 提升为 `registered`。
- **正式资产门槛**：`assets` 只接受 `registered` 词形下 `status='active'` 的 sense（触发器 §3）。

### 1.1 审计事件表与审批（V3.4.1：`registry_approvals` 取代 `registry_ctx`）

> **为什么改**：02 第三轮实测证明 `registry_ctx` 是"永续全局开关"——任何有写权限的连接插/改一行 ctx，就永久获得 01 身份（`actor='impostor-agent'` 也照收）。V3.4.1 改为**一次性、按词形、按目标状态**的审批，消费即失效。

```sql
CREATE TABLE registry_approvals (
  approval_id INTEGER PRIMARY KEY AUTOINCREMENT,
  lexeme_id   INTEGER NOT NULL REFERENCES lexemes(lexeme_id),
  target_status TEXT NOT NULL CHECK (target_status IN ('provisional','registered')),
  actor       TEXT NOT NULL CHECK (actor = 'orchestrator'),
  task_id     TEXT NOT NULL,
  reason      TEXT DEFAULT '',
  created_at  TEXT NOT NULL,
  consumed_at TEXT
);

CREATE TABLE id_registry_events (
  event_id        INTEGER PRIMARY KEY AUTOINCREMENT,
  word_id         INTEGER NOT NULL REFERENCES lexemes(lexeme_id),
  action          TEXT NOT NULL CHECK (action IN ('register','promote','demote','suspend')),
  previous_status TEXT,
  new_status      TEXT NOT NULL,
  actor           TEXT NOT NULL,
  task_id         TEXT NOT NULL,
  reason          TEXT DEFAULT '',
  ts              TEXT NOT NULL
);
```
触发器（五条，缺一不可；完整 DDL 见 §8.5(a)）：
1. `trg_approvals_append_only` —— 审批不可删；
2. `trg_approvals_no_reuse` —— 审批的 lexeme/状态/actor/task 不可改；
3. `trg_reg_needs_approval` —— 无"未消费 + 同词形 + 同目标状态"的审批则拒绝改状态；
4. `trg_reg_event` —— 改状态后自动写事件**并消费审批**；
5. `trg_events_append_only_{upd,del}` —— 事件不可改、不可删。

**实测**（`migrations/identity_lab_v341.py`）：无审批 → REJECTED；有审批 → 成功且事件 `orchestrator/TASK-9`；`consumed_at` 非空；同一审批二次使用 → REJECTED。

### 1.2 与协议 §4ter 的关系（需同步修订协议，本轮未改）
- SQLite 三表（`lexemes` / `word_lexeme` / `senses`）+ `id_registry_events` = 权威身份与审批记录。
- `_state/id_registry.json` **不再作为身份状态源**；若历史上存在同名文件，只读取并报告，不覆盖不删除（后续另行设计归档）。
- `TMP-` 前缀与未注册身份**不得进入正式资产**：由 `trg_assets_require_registered` 在 DB 层拦截（不靠 SOUL）。

---

## 2. 身份模型其余部分（沿用 V3.3，仅列变更）

| 表 | 变更 |
|---|---|
| `word_lexeme` | 不���（`record_id` PK，`word_id` → lexemes） |
| `senses` | 增加 `registry` 无关；`status` 决定能否挂资产（`active` 才可） |
| `legacy_id_map` | 不变（kind/old_id/new_id/record_id） |

## 3. 资产体系修订（B5 + B6 + 沿用 V3.3）

### 3.1 只读视图 `assets_full`（B5）
```sql
CREATE VIEW assets_full AS
SELECT a.asset_id, a.sense_id, s.word_id AS word_id, l.normalized, l.lang,
       s.sense_seq, s.status AS sense_status, l.registry_status,
       a.asset_type, a.sha256, a.version, a.verdict, a.verification_status
FROM assets a
JOIN senses  s ON s.sense_id = a.sense_id
JOIN lexemes l ON l.lexeme_id = s.word_id;
```
- 不向 `assets` 加回 `word_id`（避免错配，08 首轮实测 T5）。
- **实测**：视图返回的 `word_id` 与 `senses.word_id` 100% 一致；`INSERT INTO assets_full` 被 SQLite 拒绝（`cannot modify … because it is a view`）→ 天然只读，无需额外授权。
- 视图额外暴露 `sense_status` 与 `registry_status`：词形被降级或义项被 retire 后，下游可据此过滤，**不会因 INNER JOIN 静默丢行**（行仍在，状态可见）。

### 3.2 变体环检测（B6）
```sql
CREATE TRIGGER trg_variant_same_lang
BEFORE INSERT ON lexeme_variants
WHEN (SELECT lang FROM lexemes WHERE lexeme_id=NEW.variant_lexeme_id)
   <> (SELECT lang FROM lexemes WHERE lexeme_id=NEW.canonical_lexeme_id)
BEGIN SELECT RAISE(ABORT,'variant lang mismatch'); END;

CREATE TRIGGER trg_variant_no_cycle_ins
BEFORE INSERT ON lexeme_variants
BEGIN
  SELECT RAISE(ABORT,'variant cycle detected') WHERE EXISTS (
    WITH RECURSIVE reach(id) AS (
      SELECT NEW.canonical_lexeme_id
      UNION
      SELECT v.canonical_lexeme_id FROM lexeme_variants v JOIN reach r ON v.variant_lexeme_id = r.id
    )
    SELECT 1 FROM reach WHERE id = NEW.variant_lexeme_id
  );
END;

CREATE TRIGGER trg_variant_no_cycle_upd
BEFORE UPDATE ON lexeme_variants
BEGIN
  SELECT RAISE(ABORT,'variant cycle detected (update)') WHERE EXISTS (
    WITH RECURSIVE reach(id) AS (
      SELECT NEW.canonical_lexeme_id
      UNION
      SELECT v.canonical_lexeme_id FROM lexeme_variants v JOIN reach r ON v.variant_lexeme_id = r.id
      WHERE NOT (v.variant_lexeme_id = OLD.variant_lexeme_id AND v.canonical_lexeme_id = OLD.canonical_lexeme_id)
    )
    SELECT 1 FROM reach WHERE id = NEW.variant_lexeme_id
  );
END;
```
**canonical 是否可再作为 variant**：**允许链式**（A→B、B→C 合法），但**禁止成环**；`UNIQUE(variant_lexeme_id)` 保证"一个变体只挂一个 canonical"，链式靠 C→B→A 逐级解析。
**实测**：A→B ALLOWED；B→C ALLOWED；自关联 REJECTED；C→A REJECTED（成环）；UPDATE 造环 REJECTED；合法改挂 ALLOWED；跨语言 REJECTED。

### 3.3 资产表（沿用 V3.3 §1.6，新增注册门槛触发器）
```sql
CREATE TRIGGER trg_assets_require_registered
BEFORE INSERT ON assets
WHEN (SELECT l.registry_status FROM senses s JOIN lexemes l ON l.lexeme_id=s.word_id
      WHERE s.sense_id=NEW.sense_id) IS NOT 'registered'
  OR (SELECT s.status FROM senses s WHERE s.sense_id=NEW.sense_id) IS NOT 'active'
BEGIN SELECT RAISE(ABORT,'lexeme not registered or sense not active'); END;
```
**实测**：`provisional` 词形入库 → REJECTED。

### 3.4 已入库资产遇到状态变更（V3.4 明确定义）

| 事件 | 对已入库资产的影响 | 处理 |
|---|---|---|
| lexeme `registered → provisional`（降级） | 资产行**保留**，不自动删除、不改 verdict | 需 01 上下文 + 自动事件；`assets_full.registry_status` 变为 `provisional`，下游据此排除；**禁止**静默删除或自动降级资产 |
| sense `active → retired` | 同上，视图 `sense_status='retired'` 可见 | 同上 |
| 资产内容需替换 | 新增 `version`，不原地改（`trg_assets_no_downgrade_upd` 已禁降级） | 同 V3.3 |

**理由**：入库门槛只在 INSERT 时把关，历史资产不能被"追溯作废"；审计上通过事件表留痕，展示层按状态过滤。

## 4. 幽灵资产处置：方案 B（B2）

**对象唯一**：`ASSET-W32925-01-CARD`（原 `word_id=32925`、`sense_id='SENSE-W32925-1'`、`file_path=migrations/_work/fake.png` 不存在、`verdict=PASS`、`verification_status=verified`、`card_spec_json={}`）。**不得扩大到其他资产。**

```sql
CREATE TABLE asset_quarantine (
  original_asset_id TEXT PRIMARY KEY,
  original_sense_id TEXT,
  mapped_sense_id   TEXT,                 -- 由 legacy_id_map 映射，如 W000003-S01
  original_verdict  TEXT,
  original_verification_status TEXT,
  file_path         TEXT,
  sha256            TEXT,                 -- 原数据若无则 NULL，不补造
  payload_json      TEXT,                 -- 原 card_spec / 审核记录原样
  quarantine_status TEXT NOT NULL CHECK (quarantine_status = 'UNVERIFIABLE'),
  reason            TEXT NOT NULL,        -- 'missing_file'
  evidence          TEXT NOT NULL,        -- 'os.path.exists(fake.png)=false'
  quarantined_at    TEXT NOT NULL
);
```
处置规则（迁移事务内执行）：
1. 由 `legacy_id_map` 求 `mapped_sense_id`（32925 → `W000003-S01`，已由 dry-run 复算）。
2. **保留旧 `asset_id`**，写入隔离行；`original_verdict`/`original_verification_status` 仅作历史，**不构成有效审核状态**。
3. **不写 `asset_file`**（文件不存在，写内容记录=伪造）；`sha256` 保留原值并标注不可核验。
4. 从 `assets` / `assets_card` / `asset_ingest_log` 移除该行，但三表的原始值以 `payload_json` 完整留存。
   **删除顺序有硬约束**（实测：FK ON 时先删父表必失败 `FOREIGN KEY constraint failed`）：
   `assets_card` → `asset_ingest_log` → `assets`。三步必须在同一事务内，且每一行删除前先把原值写入隔离行/证据字段。
5. 不出现在 `assets_full`、不参与卡片选图与有效资产统计。
6. 旧表 `*_4b_tmp` 保留归档 → 原始证据可对账/恢复。
**实测**：隔离状态字段被 CHECK 限制为 `UNVERIFIABLE`（写 `VERIFIED` 被拒）；隔离行不出现在 `assets`。

## 5. 生产迁移停机策略（B3，本轮不执行）

### 5.1 副本阶段（本轮及下一轮）
- 在**全新副本**上执行（不动 4B′ 基线 `vocabflash.copy.db`）。
- 不需要停生产应用。
- 记录：迁移耗时、每步耗时、回滚耗时、最终 checksum。

### 5.2 未来生产迁移前置（硬条件，缺一即中止）
1. 停 uvicorn（`stop.bat`）。
2. 停所有写入者：定时任务、Agent、后台脚本、外部脚本；确认无活动连接（`PRAGMA` 观察 + 连接计数）。
3. `PRAGMA wal_checkpoint(TRUNCATE)`。
4. 建立并校验备份（`integrity_check` + sha256），备份与迁移同一维护窗口内完成。
5. **停写保持到迁移提交且全部验收通过**。
6. 任一步失败 → 先恢复备份并校验，再恢复应用。
7. 无法确认写入者全停 → **直接中止**，不做"尽力而为"。
8. 停机时长与窗口，须在副本演练后单独报告并申请批准。

## 6. POS（B4，沿用 V3.3 §5 的权威口径）

不自动拆分。`definition_full` 逐字（验收 11,809/11,809 哈希一致）；`pos_tags` 为复合标签**展开后**的数组；`part_of_speech` 取首标签（`a.`→adj、`ad.`→adv）；`parse_status` ∈ {parsed, partial, unparsed}，**仅 8 条无标签记录**可为 `unparsed`。
权威数字：leading **11,679（98.9%）**；多 POS **4,448（37.67%）**；无标签 **8**；分布 0:8 / 1:7,353 / 2:3,366 / 3:861 / 4:188 / 5:31 / 6:2。

## 7. 迁移事务顺序（继承 V3.3 §4，增加 B1/B2 步骤）

```
 0. 停写 + 三份备份（sha256 + integrity_check）+ 冲突预检（事务外）
 1. PRAGMA foreign_keys=OFF（事务外）
 2. BEGIN IMMEDIATE
 3.    13 张对象改名 *_4b_tmp（9 张重建 + migration_meta/legacy_enum_map/task_state/batch_reports）
       保存并 DROP 触发器；DROP 同名索引；`DROP VIEW IF EXISTS assets_full`
 4.    建表（不含视图）：lexemes / word_lexeme / senses / sense_records / lexeme_variants
              / registry_approvals / id_registry_events / legacy_id_map / migration_meta
              / asset_file / asset_file_path / asset_candidates / assets
              / assets_real_photo / assets_card / assets_ai / asset_ingest_log
              / asset_quarantine
 5.    staging：_stage_record(11,809) → _stage_lexeme(5,907)
 6.    lexemes（registry_status='registered'）→ 事件 5,907 条 → word_lexeme(11,809)
 7.    senses(11,809) → sense_records(11,809) → legacy_id_map(17,716)
 8.    lexeme_variants（3 组，inferred）
 9.    值级 remap；幽灵资产 → asset_quarantine（§4），从 assets 三表移除
10.    （无重复建表 —— V3.2 缺陷已修）
11.    重建全部触发器与索引；随后创建视图 `assets_full`（必须在全部改名完成后）
12.    事务内完整性检查（含 registry 事件数、隔离行数、视图一致性）
13.    migration_meta
14. COMMIT
15. PRAGMA foreign_keys=ON（断言=1）
16. 复核（只读）：quick_check / integrity_check / 计数 / checksum
```

## 8. 验收指标（V3.4 增量，其余沿用 V3.3 §8）

| # | 指标 | 预期 |
|---|---|---|
| V20 | `registry_status` 覆盖 | 5,907 个历史词形全部 `registered`；无 NULL |
| V21 | 登记事件 | `id_registry_events` 行数 = 5,907（迁移）+ 后续每次变更 1 条 |
| V22 | 事件不可变 | UPDATE/DELETE 事件表被拒（触发器存在） |
| V23 | 注册门槛 | `provisional` 词形的 sense 无法入库（反例测试） |
| V24 | 隔离完整性 | 1 行 `UNVERIFIABLE`，`mapped_sense_id` 命中新 senses，`assets` 中 0 行 |
| V25 | 视图一致性 | `assets_full.word_id` 与 `senses.word_id` 全等；视图不可写 |
| V26 | 环检测 | A→B、B→C 通过；C→A、UPDATE 造环、跨语言、自关联全部被拒 |

## 8.5 V3.4.1 修订（第三轮审查后；机制已实测：`migrations/identity_lab_v341.py`）

### (a) `registry_approvals` 取代 `registry_ctx`（02：ctx 是永续全局开关）
```sql
CREATE TABLE registry_approvals (
  approval_id INTEGER PRIMARY KEY AUTOINCREMENT,
  lexeme_id   INTEGER NOT NULL REFERENCES lexemes(lexeme_id),
  target_status TEXT NOT NULL CHECK (target_status IN ('provisional','registered')),
  actor       TEXT NOT NULL CHECK (actor = 'orchestrator'),
  task_id     TEXT NOT NULL,
  reason      TEXT DEFAULT '',
  created_at  TEXT NOT NULL,
  consumed_at TEXT
);
CREATE TRIGGER trg_approvals_append_only BEFORE DELETE ON registry_approvals
BEGIN SELECT RAISE(ABORT,'approvals are append-only'); END;
CREATE TRIGGER trg_approvals_no_reuse
BEFORE UPDATE OF lexeme_id, target_status, actor, task_id ON registry_approvals
BEGIN SELECT RAISE(ABORT,'approval identity is immutable'); END;

CREATE TRIGGER trg_reg_needs_approval
BEFORE UPDATE OF registry_status ON lexemes
WHEN NEW.registry_status <> OLD.registry_status
 AND NOT EXISTS (SELECT 1 FROM registry_approvals a
                 WHERE a.lexeme_id=NEW.lexeme_id AND a.target_status=NEW.registry_status
                   AND a.consumed_at IS NULL)
BEGIN SELECT RAISE(ABORT,'no unconsumed 01 approval for this lexeme/status'); END;

CREATE TRIGGER trg_reg_event AFTER UPDATE OF registry_status ON lexemes
WHEN NEW.registry_status <> OLD.registry_status
BEGIN
  INSERT INTO id_registry_events(word_id,action,previous_status,new_status,actor,task_id,reason,ts)
  SELECT NEW.lexeme_id,'register',OLD.registry_status,NEW.registry_status,
         a.actor,a.task_id,COALESCE(a.reason,''),datetime('now')
  FROM registry_approvals a
  WHERE a.lexeme_id=NEW.lexeme_id AND a.target_status=NEW.registry_status AND a.consumed_at IS NULL;
  UPDATE registry_approvals SET consumed_at=datetime('now')
  WHERE approval_id=(SELECT MIN(approval_id) FROM registry_approvals
                     WHERE lexeme_id=NEW.lexeme_id AND target_status=NEW.registry_status
                       AND consumed_at IS NULL);
END;
```
**实测**：无审批提升 → REJECTED；有审批 → 成功 + 事件 `orchestrator/TASK-9`；审批 `consumed_at` 非空；同一审批二次使用 → REJECTED。
**历史批量登记（B1.3 合规做法）**：先为 5,907 个词形各写 1 条 `target_status='registered'`、`task_id='4C1-MIGRATION'` 的审批，再批量 UPDATE → 自动产生 5,907 条事件（不是无审批"追认"）。

### (b) 资产身份列不可改（08：可改 `sense_id` 绕过注册门槛）
```sql
CREATE TRIGGER trg_assets_retarget_guard
BEFORE UPDATE OF sense_id, asset_type, sha256, version ON assets
BEGIN SELECT RAISE(ABORT,'asset identity columns are immutable'); END;
```
**实测**：改 `sense_id`/`sha256`/`version` 全部 REJECTED。
**降级/退休**：已入库资产保留，`assets_full` 暴露 `sense_status`/`registry_status` 供过滤；禁止追溯删除（§3.4）。

### (c) 隔离内容不得回流（06：sha 空值 + 不建 asset_file 可重放）
```sql
CREATE TRIGGER trg_asset_file_no_quarantined_sha
BEFORE INSERT ON asset_file
WHEN NEW.sha256 IN (SELECT sha256 FROM asset_quarantine WHERE sha256 IS NOT NULL)
BEGIN SELECT RAISE(ABORT,'sha256 belongs to a quarantined asset'); END;
```
- `asset_ingest_log.result` 扩展为 `('inserted','reused','rejected','quarantined')`；
- 幽灵资产日志**保留**，写 `result='quarantined'`、保留原 `asset_id` → 审计链不断，同键重放被 UNIQUE 拦。
**实测**：隔离 sha 再入 `asset_file` → REJECTED；直接写 `assets` → FK 失败；`quarantined` 日志可写；同键重放 → UNIQUE 失败。

### (d) 变体同语言覆盖 UPDATE + canonical 解析规则
```sql
CREATE TRIGGER trg_variant_lang_upd BEFORE UPDATE ON lexeme_variants
WHEN (SELECT lang FROM lexemes WHERE lexeme_id=NEW.variant_lexeme_id)
  <> (SELECT lang FROM lexemes WHERE lexeme_id=NEW.canonical_lexeme_id)
BEGIN SELECT RAISE(ABORT,'variant lang mismatch (update)'); END;
```
**canonical 解析**：沿 `variant→canonical` 向上追溯至无出边者；链深上限 32，超过即报数据异常。链式 A→B→C 合法，成环由触发器拒绝（02 已用 1,200 节点链实测无递归问题）。

### (e) 第三轮仍未闭合（记录在案）
1. **DB 无法证明"谁"是 01**：`actor` 仍为写入方自报；真正的角色认证须在 08 服务层（本轮禁改 `backend/app/`）。DB 层只能保证"每次变更有审批 + 事件留痕 + 不可篡改"。
2. **应用连接 `PRAGMA foreign_keys` 现状为 0**（06 全库检索 `backend/app` 0 处设置）→ 迁移前必须在服务层统一开启。
3. **停机清单**需补：`-wal`/`-shm` 句柄、Windows rename/覆盖不对称、备份必须用 `sqlite3.backup()` 而非 `cp`、迁移后确认应用连接 FK=ON。
4. **`assets_full` 只读性**依赖视图语义（已实测不可写）；若未来加 `INSTEAD OF` 触发器需重新审查。

## 9. 待办与未决

1. **协议 §4ter 尚未修订**（本轮禁止改 PROTOCOL）；B1 落文后需协议同步，否则协议与 DB 事实不一致。
2. B2 的实际清理/迁移**未执行**（禁令），仅在设计中定稿。
3. B3 生产停机窗口需在副本演练后单独申请。
4. 迁移耗时、回滚耗时：需副本演练实测（本轮只做机制实验，未跑全量迁移）。

# PHASE4C-1-MIGRATION-DESIGN-V3.md — 四层身份模型迁移设计 V3.2（已吸收三份独立审查）

日期：2026-11-04　　项目根：`D:\VocaFlash-完整可运行版-20260906\VocaFlash`
**性质：设计稿。本轮未执行任何迁移，未修改生产库与 4B′ 副本，未修改 `backend/app/`。**
取代 `PHASE4C-1-MIGRATION-DESIGN.md`（V2），V2 保留作历史对照。
V3 变化见 `PHASE4C-1-V3-CHANGELOG.md`。

证据来源：4B′ 副本 `migrations/_work/vocabflash.copy.db`（只读，sha256 `bdb51bef…`）+ 独立临时库实验 `migrations/_work/fklab/` + 内存 dry-run `migrations/_work/staging_dryrun_v3.json`。

---

## 0. 已生效的三项人工裁定（不可再讨论）

### 裁定 1：同形异义共用 `word_id`
`May/may`、`AD/ad`、`Pacific/pacific` **各共用一个 `word_id`**，不同语义各建独立 `sense_id`。
**协议与设计统一口径：`word_id` 是词形级身份，不是词位级身份；同形异义由 `sense_id` 层表达。**
`has_proper_noun` 仅作辅助信息，**不替代**义项区分；历史义项一律不自动合并。
L1 基数保持 **5,907**（以迁移前现场核验为准；本次复核仍为 5,907）。

### 裁定 2：正字法变体不自动折叠
`world-wide/worldwide`、`good-bye/goodbye`、`hard-working/hardworking` **各自保留独立 `word_id`**，用 `lexeme_variants` 建立显式关系。
禁止：归一化去连字符、自动合并 lexeme、因变体覆盖历史 words、把无词典证据的关系标成 `source_confirmed`。
默认 `evidence_status='inferred'`。

### 裁定 3：`lang` 进入词形唯一键
`UNIQUE(normalized, lang)`，**不得**用 `UNIQUE(normalized)`。
- 本次英语数据迁移**显式写入 `lang='en'`**，不依赖默认值。
- 新建词形必须显式提供 `lang`。
- 格式定义：BCP-47 主语言子标签，小写（`en` / `ja` / `zh`）；本项目当前仅 `en`。
- 其他语言相同拼写**不得**与英语共用 `word_id`。

---

## 1. 目标 Schema（V3）

### 1.1 lexemes（L1 词形身份）
```sql
CREATE TABLE lexemes (
  lexeme_id       INTEGER PRIMARY KEY AUTOINCREMENT,   -- ← word_id
  normalized      TEXT NOT NULL,
  lang            TEXT NOT NULL,                        -- 裁定 3：显式，BCP-47 主标签小写
  display_form    TEXT NOT NULL,                        -- 首见记录原始拼写（保留大小写）
  first_record_id INTEGER NOT NULL,                     -- 首见记录（MIN(record_id)，稳定）
  has_proper_noun INTEGER NOT NULL DEFAULT 0,
  norm_version    TEXT NOT NULL,
  first_seen      TEXT NOT NULL,
  UNIQUE(normalized, lang)
);
```
- `display_form` 定义即取自 `first_record_id` 那条记录的 `words.word`（**规则本身即保证一致**，不构成独立校验；能证伪的是"规则可复现"——见下条敏感性实测）。
- **规则敏感性实测**：与「最高频拼写」规则相比，5,907 个词形中只有 **1 个**（`wheel`：首见 `Wheel`、最高频 `wheel`）会不同；最高频存在平票的词形 8 个。说明该规则选择对结果影响极小，选 `MIN(record_id)` 是为**可复现**而非审美。
- 词卡实际展示的拼写应取自该 sense 对应记录的 `words.word`（已完整保留），因此 `may/May` 这类共用词形不会导致卡片显示错误大小写。
- **变体的 canonical 选择规则（V3.2 补，02 指出 V3 未定义）**：先看词典 headword 证据（`source_confirmed`）；无证据时取记录数多者；仍平票取 `lexeme_id` 较小者。规则写死以避免实现分歧，且**不因 canonical 而合并 word_id**。
- 大小写原件仍完整保存在 `words.word`（L2），L1 只提供展示用规范形。

### 1.2 word_lexeme（L2 → L1）
```sql
CREATE TABLE word_lexeme (
  record_id INTEGER PRIMARY KEY REFERENCES words(id),
  word_id   INTEGER NOT NULL REFERENCES lexemes(lexeme_id),
  UNIQUE(record_id)
);
CREATE INDEX idx_wl_word ON word_lexeme(word_id);
```
`record_id` 作主键 = 结构上保证"一条历史记录恰好一条词形映射"。

### 1.3 senses（L3）
```sql
CREATE TABLE senses (
  sense_id        TEXT PRIMARY KEY,                     -- 'W000123-S01'
  word_id         INTEGER NOT NULL REFERENCES lexemes(lexeme_id),
  sense_seq       INTEGER NOT NULL,
  part_of_speech  TEXT DEFAULT '',                       -- 首个 POS 标签（解析失败为空）
  pos_tags        TEXT NOT NULL DEFAULT '[]',            -- JSON 数组，保留全部 POS
  parse_status    TEXT NOT NULL DEFAULT 'unparsed'
                  CHECK (parse_status IN ('parsed','partial','unparsed')),
  definition_full TEXT NOT NULL,                         -- 原始 meaning 逐字保留
  definition_zh   TEXT DEFAULT '',
  definition_en   TEXT DEFAULT '',
  semantic_type   TEXT CHECK (semantic_type IN ('concrete','action','abstract','mixed')),
  photoability    TEXT CHECK (photoability IN ('high','medium','low','not_applicable','unknown')),
  photoability_basis TEXT DEFAULT '',
  evidence_status TEXT CHECK (evidence_status IN ('source_confirmed','inferred','uncertain','unavailable')),
  identity_status TEXT NOT NULL DEFAULT 'UNKNOWN'
                  CHECK (identity_status IN ('UNKNOWN','CONFIRMED','MERGED')),
  status          TEXT NOT NULL DEFAULT 'active',
  origin          TEXT NOT NULL DEFAULT 'legacy_per_record',
  created_at      TEXT NOT NULL,
  UNIQUE(word_id, sense_seq)
);
```
**POS 处理（裁定外的硬约束，来自 06 审查与 §5 审计）**：`part_of_speech` 只放首个标签，**但 `definition_full` 必须逐字保留原文**，且 `pos_tags` 记录全部标签、`parse_status` 标记解析状态。**不得静默截断后续词性内容。**

### 1.4 sense_records（L3 ↔ L2）
```sql
CREATE TABLE sense_records (
  sense_id  TEXT NOT NULL REFERENCES senses(sense_id),
  record_id INTEGER NOT NULL REFERENCES words(id),
  relation  TEXT NOT NULL DEFAULT 'source'
            CHECK (relation IN ('source','merged_from','evidenced_by')),
  PRIMARY KEY (sense_id, record_id)
);
```

### 1.5 lexeme_variants（裁定 2，V3 重构：双 lexeme_id）
```sql
CREATE TABLE lexeme_variants (
  variant_lexeme_id   INTEGER NOT NULL REFERENCES lexemes(lexeme_id),
  canonical_lexeme_id INTEGER NOT NULL REFERENCES lexemes(lexeme_id),
  variant_type        TEXT NOT NULL
                      CHECK (variant_type IN ('hyphen','apostrophe','case','space')),
  evidence_status     TEXT NOT NULL DEFAULT 'inferred'
                      CHECK (evidence_status IN ('source_confirmed','inferred','uncertain')),
  note                TEXT DEFAULT '',
  created_at          TEXT NOT NULL,
  PRIMARY KEY (variant_lexeme_id, canonical_lexeme_id),
  UNIQUE (variant_lexeme_id),                 -- 一个变体只能挂一个 canonical（02 C5）
  CHECK (variant_lexeme_id <> canonical_lexeme_id)
);
```
约束落实（DB 级 + 触发器）：
```sql
CREATE TRIGGER trg_variant_same_lang
BEFORE INSERT ON lexeme_variants
WHEN (SELECT lang FROM lexemes WHERE lexeme_id = NEW.variant_lexeme_id)
   <> (SELECT lang FROM lexemes WHERE lexeme_id = NEW.canonical_lexeme_id)
BEGIN SELECT RAISE(ABORT, 'variant lang mismatch'); END;
```
- 两个 lexeme 必须存在（FK 保证）；同语言（触发器保证）；不能自关联（CHECK）；同一关系不重复（复合主键）。
- **登记变体不合并 word_id**，`words.word` 原拼写不变。

### 1.6 资产体系（V3.2：吸收 08 两轮审查，四条硬绳全部闭合）

**(a) 文件层去重 + 多路径承载**（修正：一个 sha 可对应多个物理文件，实测 10,399 文件仅 4,617 种内容）
```sql
CREATE TABLE asset_file (
  sha256     TEXT PRIMARY KEY,          -- 内容身份
  file_format TEXT NOT NULL CHECK (file_format IN ('jpg','jpeg','png','webp','gif')),
  bytes      INTEGER NOT NULL CHECK (bytes > 0),
  width      INTEGER DEFAULT 0 CHECK (width >= 0),
  height     INTEGER DEFAULT 0 CHECK (height >= 0),
  created_at TEXT NOT NULL
);
CREATE TABLE asset_file_path (
  sha256   TEXT NOT NULL REFERENCES asset_file(sha256),
  file_path TEXT NOT NULL,
  source_record_id INTEGER REFERENCES words(id),   -- 图片按 words.id 命名，可回溯
  is_canonical INTEGER NOT NULL DEFAULT 0 CHECK (is_canonical IN (0,1)),
  PRIMARY KEY (sha256, file_path)
);
-- 每个内容只允许一条 canonical 路径
CREATE UNIQUE INDEX ux_afp_canonical ON asset_file_path(sha256) WHERE is_canonical = 1;
```

**(b) 候选层（新增，解决"审核时还没有 PASS"的循环依赖）**
```sql
CREATE TABLE asset_candidates (
  candidate_id TEXT PRIMARY KEY,
  sense_id     TEXT NOT NULL REFERENCES senses(sense_id),
  asset_type   TEXT NOT NULL CHECK (asset_type IN ('real_photo','programmatic_card','ai_generated')),
  sha256       TEXT NOT NULL,
  file_path    TEXT NOT NULL,
  bytes        INTEGER NOT NULL,
  width        INTEGER DEFAULT 0,
  height       INTEGER DEFAULT 0,
  version_intent INTEGER NOT NULL DEFAULT 1,
  payload_json TEXT NOT NULL DEFAULT '{}',   -- 实拍授权 6 字段 / 词卡 card_spec / AI model+task_id+prompt+回执
  verdict      TEXT CHECK (verdict IN ('PASS','REVISE','REJECT')),
  verdict_by   TEXT DEFAULT '', verdict_at TEXT DEFAULT '', verdict_reason TEXT DEFAULT '',
  status       TEXT NOT NULL DEFAULT 'pending'
               CHECK (status IN ('pending','consumed','rejected','quarantined')),
  created_at   TEXT NOT NULL,
  UNIQUE(sense_id, asset_type, sha256, version_intent)
);
```
**理由**：04/05 产出候选必须有落点，06 才能审核；若候选直接进 `assets`，`trg_assets_must_pass` 会形成"先有 verdict 才能插行、先插行才有 verdict"的死循环（08 实测 T9 已证）。

**(c) 正式资产（只收 PASS+verified）**
```sql
CREATE TABLE assets (
  asset_id   TEXT PRIMARY KEY,
  sense_id   TEXT NOT NULL REFERENCES senses(sense_id),
  asset_type TEXT NOT NULL CHECK (asset_type IN ('real_photo','programmatic_card','ai_generated')),
  sha256     TEXT NOT NULL REFERENCES asset_file(sha256),
  version    INTEGER NOT NULL DEFAULT 1 CHECK (version >= 1),
  verdict    TEXT NOT NULL CHECK (verdict = 'PASS'),
  verification_status TEXT NOT NULL CHECK (verification_status = 'verified'),
  verdict_by TEXT NOT NULL CHECK (length(verdict_by) > 0),
  verdict_at TEXT NOT NULL, verdict_reason TEXT DEFAULT '',
  created_at TEXT NOT NULL,
  UNIQUE(sense_id, asset_type, version)      -- ← 唯一的版本身份键（V3.1 的两个键自相矛盾，已废）
);
```
- **删除 `assets.word_id`**：`word_id` 由 `senses.word_id` 唯一决定，冗余列只会产生不一致（08 实测 T5：sense 属 lexeme 2 而 word_id 写 1 → ALLOWED）。需要时用视图 `assets_full` join 出 `word_id`。
- **删除 `source_type`**：与 `asset_type` 同枚举同语义，保留会产生背离（实测 T6）。类型只在 `asset_type` 一处表达。

**(d) 门禁触发器：NULL 安全 + 覆盖 UPDATE + 禁止降级**
```sql
CREATE TRIGGER trg_assets_pass_only_ins
BEFORE INSERT ON assets
WHEN NEW.verdict IS NOT 'PASS'
  OR NEW.verification_status IS NOT 'verified'
  OR NEW.verdict_by IS NULL OR NEW.verdict_by = ''
BEGIN SELECT RAISE(ABORT, 'asset must be PASS + verified + attributed'); END;

CREATE TRIGGER trg_assets_no_downgrade_upd
BEFORE UPDATE OF verdict, verification_status, sha256, asset_type, sense_id, version ON assets
WHEN NEW.verdict IS NOT 'PASS' OR NEW.verification_status IS NOT 'verified'
BEGIN SELECT RAISE(ABORT, 'verified asset cannot be downgraded in place'); END;
```
- 用 `IS NOT` 而非 `NOT (...)`：后者在 NULL 上求值为 NULL，会让"全空行"绕过（08 实测 N1）。
- UPDATE 门禁补上"已入库资产被静默降级"的漏洞（实测 T3）。

**(e) 幂等：一把钥匙，两表同事务**
```sql
CREATE TABLE asset_ingest_log (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  task_id    TEXT NOT NULL,
  sense_id   TEXT NOT NULL REFERENCES senses(sense_id),
  asset_type TEXT NOT NULL,
  sha256     TEXT,                       -- 被拒候选可能没有合法内容哈希 → 允许 NULL
  version    INTEGER,
  asset_id   TEXT REFERENCES assets(asset_id),   -- 被拒记录没有正式资产 → 允许 NULL
  result     TEXT NOT NULL CHECK (result IN ('inserted','reused','rejected')),
  reason     TEXT DEFAULT '',            -- 被拒原因（license_unconfirmed / REJECT 等）
  ingested_at TEXT NOT NULL,
  UNIQUE(task_id, sense_id, asset_type, sha256, version),
  CHECK (result = 'rejected' OR (sha256 IS NOT NULL AND asset_id IS NOT NULL AND version IS NOT NULL))
);
```
- `assets.UNIQUE(sense_id, asset_type, version)` 与 log 的键**同维**（都含 sense/type/version），不再出现"assets 允许 v2、log 拒绝"或"新 task 同 sha log 多一行、assets 只有一行"的背离。
- log 与 assets **必须同一事务**；崩溃窗口下不允许"log 已提交、assets 未写"。
- 命中幂等 → 返回原 `asset_id` + `result='reused'`，**不再写新日志行**。

## 2. 两层 staging（V3 修复：不得把 11,809 行直接插进 5,907 唯一键）

### 2.1 第一层：`_stage_record`（每历史记录一行，11,809）
| 列 | 含义 | 取值 |
|---|---|---|
| `record_id` | `words.id` | 原值 |
| `normalized` | 归一化拼写 | §2.3 函数 |
| `display_form` | 原始拼写 | `words.word` 逐字 |
| `lang` | 语言 | 显式 `'en'` |
| `proper_evidence` | 是否出现过首字母大写 | `1/0` |
| `norm_version` | 归一化版本 | `norm-v1-nfkc-casefold` |
| `deck_id` | deck | 原值（供 sense 编号） |

### 2.2 第二层：`_stage_lexeme`（每 `(normalized, lang)` 一行，5,907）
| 列 | 确定性规则 |
|---|---|
| `normalized`, `lang` | 分组键 |
| `first_record_id` | `MIN(record_id)`（稳定，与输入顺序无关） |
| `display_form` | `first_record_id` 那条记录的 `words.word`（**不是 MIN(word)**，避免大小写被字典序决定） |
| `has_proper_noun` | `MAX(proper_evidence)`（任一记录出现大写即 1） |
| `norm_version` | 统一为本轮版本 |

### 2.3 归一化函数（唯一实现）
```python
NORM_VERSION = "norm-v1-nfkc-casefold"
def normalize_word(s: str) -> str:
    s = unicodedata.normalize("NFKC", (s or "").strip())
    s = s.replace("\u2019", "'").replace("\u2018", "'").replace("`", "'")
    s = re.sub(r"\s+", " ", s)
    return s.casefold()
```
- 与 `lower(trim())` 在现数据上**逐行一致**（全 ASCII），故仍得 5,907。
- **不删除连字符**（裁定 2）。
- 每连接 `PRAGMA foreign_keys=ON` 由应用层统一设置，不依赖默认值。

### 2.4 内存 dry-run 实测（`migrations/_work/staging_dryrun_v3.json`）
| 项 | 结果 |
|---|---|
| Layer1 行数 | **11,809** |
| Layer2 词形数 | **5,907** |
| 唯一键冲突 | **0** |
| 每条 record 恰好一条 lexeme 映射 | **是** |
| sense 三元组 | 11,809，`sense_id` 唯一 11,809 |
| `display_form` 与 `first_record_id` 不一致 | **0** |
| 输入**完全逆序**后 checksum | **完全相同** |
| `mapping_checksum` | `c80e8a16c6acc86f671ae3c614faaa2a50e2f7e026ef64e7d7ce71eb92a650f7` |
| `word_lexeme_checksum` | `3d91492b871d3b52aade5640dfb11650a7247f9ad381edce9a24c1d32360fd3d` |

`May` 组实测：`{('may','en'): {first_record_id: 33646, display_form: 'may', proper: 1, n: 3}}` —— 共用 1 个 word_id、3 条记录各 1 个 sense（裁定 1）。
`worldwide` 与 `world-wide` 均为独立词形（裁定 2）。

---

## 3. SQLite 外键与 rename：实测结论（V3.2 更新，`migrations/fk_rename_lab_v2.py`）

环境：项目 venv **Python 3.11.15 / SQLite 3.53.1**。实验库 `migrations/_work/fklab_v2/lab.db`（独立，非项目库）。原始输出：`_work/fklab_v2/result.json`。

### 3.1 2×2 因子实验（`legacy_alter_table` × `foreign_keys`）
| foreign_keys | legacy_alter_table | rename 后 assets 的外键指向 | foreign_key_check 违规 |
|---|---|---|---|
| 0 | 0 | `senses_old`（已改写） | 0 |
| 0 | 1 | `senses`（**未改写 → 悬挂**） | **2** |
| 1 | 0 | `senses_old`（已改写） | 0 |
| 1 | 1 | `senses_old`（已改写） | 0 |

**结论（与 06 的归因不同，以实测为准）**：改写由**两个开关共同决定**——只有 `foreign_keys=OFF` **且** `legacy_alter_table=ON` 时才不改写并产生悬挂。06 报告称"唯一决定因素是 legacy_alter_table"，其 2×2 里 `fk=ON/legacy=ON` 一行为 `senses_old`，恰与本实验第 4 行一致，因此该结论应修正为"组合条件"。
**对迁移的意义**：不论哪种组合，**都不能依赖 rename 的自动改写**，必须重建子表。

### 3.2 rename 之后的三处静默副作用
| 副作用 | 实测 |
|---|---|
| 触发器体被改写 | `trg_card_guard` 的 SQL 变成 `… FROM "assets_4b_tmp" …` → 守卫会去查旧表 |
| 索引名不释放 | `assets` 改名后 `idx_assets_sense` 仍占用该名，新建同名索引报 `index idx_assets_sense already exists` |
| `sqlite_sequence` 跟随改名 | `asset_ingest_log` 的序列行名随 rename 变化（DROP 才清除） |

### 3.3 DROP 父表会连带打断触发器
在事务内 `DROP TABLE assets` 后立刻 `ALTER TABLE assets_new RENAME TO assets` → **报错** `error in trigger trg_card_guard: no such table: main.assets`。
**必须**：先 `DROP TRIGGER`（记录其 DDL）→ 换表 → 按原 DDL 重建触发器。

### 3.4 值级重映射（V3.1 漏项）
FK 关闭时把旧的 `SENSE-W32925-1` 原样写入新 `assets`：`foreign_key_check` 报 1 条悬挂，且 `assets` 的外键目标已变成 `senses_4b_tmp` —— 行在、表不对、值也不对。

### 3.5 正确顺序（实测通过）
`rename 旧表 → 新表改最终名 → DROP 触发器 → 重建子表 → 重建触发器`：`assets` 的 FK 目标 = `senses`，事务内 `foreign_key_check` 仅剩"尚未重建的子表"违规（随重建消除）。

### 3.6 进程被杀（真 SIGKILL，非 Python 异常）
子进程 `BEGIN IMMEDIATE` + `ALTER TABLE` 后被 `kill()`：数据库自动回滚，表名/行数与迁移前一致，`foreign_key_check` 0 违规。→ 说明 SQLite 日志能守住原子性，**前提是所有结构变更都在同一事务内**。

### 3.7 备份恢复
`sqlite3.backup()` 生成 `backup.db` 后删除源表数据 → 备份库 `assets` 仍为 1 行、`integrity_check=ok`。→ V14 从"设计"升级为"已实测"。

## 4. 迁移事务顺序（V3.3：名称冲突全量枚举、建表只做一次、判定全进事务）

### 4.0 执行前置条件
1. **停写**：迁移期间停止 uvicorn（`stop.bat`）与所有写入连接。生产 WAL 现 8.3 MB 且仍在增长；不停写则"备份→BEGIN"窗口的写入会在回滚时静默丢失，`words` 行数也会漂移。
2. **备份三份并各记 sha256 + `integrity_check`**：`copy-base.db`（迁移前基线）、`copy-pre4c1.db`（迁移前即时）、迁移后 `copy-post4c1.db`（复核用）。
3. **`words` 行数 = 11,809`、`quick_check=ok`、WAL 已 checkpoint。
4. **名称冲突全量预检**：4B′ 已有 **9 张**将被重建的表，必须先改名为 `*_4b_tmp`（不是 3 张）：
   `lexemes, word_lexeme, senses, sense_evidence, assets, assets_real_photo, assets_card, assets_ai, asset_ingest_log`
   同时保存 3 个类型守卫触发器的 DDL 文本，并 `DROP TRIGGER`（`DROP TABLE` 后 RENAME 会报 `error in trigger …`，实测 §3.3）。
5. **索引名释放**：`idx_senses_word`、`idx_word_lexeme_key`、`idx_sense_evidence`、`idx_assets_sense` 等改名后仍占用原名（实测），必须先 `DROP INDEX` 再建。

### 4.1 事务骨架（**每张表只建一次**）
```
 0. 停写 + 三份备份（含 sha256/integrity_check）+ 冲突预检（事务外）
 1. 连接 A：PRAGMA foreign_keys=OFF      ← 必须在 BEGIN 之前
 2. BEGIN IMMEDIATE
 3.   旧表改名 → *_4b_tmp（9 张）；保存并 DROP 触发器；DROP 同名索引
 4.   建新表（全部，仅此一次）：
        lexemes, word_lexeme, senses, sense_records, lexeme_variants,
        asset_file, asset_file_path, asset_candidates, assets,
        assets_real_photo, assets_card, assets_ai, asset_ingest_log,
        legacy_id_map, migration_meta
 5.   staging：_stage_record（11,809）→ _stage_lexeme（5,907）
 6.   INSERT lexemes（按 normalized,lang 升序）→ word_lexeme（11,809）
 7.   INSERT senses（词形内按 deck_id,record_id 编号；POS 三件套）
      → sense_records（11,809）→ legacy_id_map（17,716 行）
 8.   INSERT lexeme_variants（3 组，inferred）
 9.   值级重映射：按 legacy_id_map 把旧 sense_id 映射为新 sense_id
        · assets / asset_ingest_log / sense_evidence 逐行 remap
        · 幽灵资产按 §7 方案处理（需授权）
10.  （已并入步骤 4/9，不再重复建 assets —— V3.2 此处重复建表，06 判定为缺陷）
11.  重建全部触发器 + 索引
12.  事务内完整性检查（任一失败 → ROLLBACK）：
       · 逐表 foreign_key_list 目标 == 最终表名
       · foreign_key_check == []
       · 值级悬挂：assets / asset_ingest_log / sense_evidence LEFT JOIN senses 为空
       · 计数：11,809 / 5,907 / 11,809 / 11,809 / legacy_id_map 17,716
       · definition_full 与 words.meaning 逐行哈希一致
       · sqlite_master 中不得存在引用 `*_4b_tmp` 的 trigger/view/REFERENCES
       · sqlite_sequence 无 `*_4b_tmp` 行；`sqlite_sequence('lexemes') = 5907`
13.  INSERT migration_meta（列见下）
14. COMMIT
15. 连接 A：PRAGMA foreign_keys=ON → 断言 == 1
16. 提交后复核（只读）：quick_check / integrity_check / 计数 / checksum 比对；
    不一致 → 用 copy-pre4c1.db 整库还原（§5 给出命令级脚本）
```

### 4.2 `legacy_id_map` 与 `migration_meta` 的 DDL（V3.2 只引用未定义）
```sql
CREATE TABLE legacy_id_map (
  kind        TEXT NOT NULL CHECK (kind IN ('lexeme','sense')),
  old_id      TEXT NOT NULL,          -- 'bank' / 'SENSE-W32925-1'
  new_id      TEXT NOT NULL,          -- 'W000123' / 'W000123-S01'
  record_id   INTEGER,
  migrated_at TEXT NOT NULL,
  PRIMARY KEY (kind, old_id)
);
CREATE INDEX idx_legacy_map_new ON legacy_id_map(new_id);

CREATE TABLE migration_meta (
  version            TEXT PRIMARY KEY,
  applied_at         TEXT NOT NULL,
  norm_version       TEXT NOT NULL,
  mapping_checksum   TEXT NOT NULL,
  word_lexeme_checksum TEXT NOT NULL,
  pre_words_count    INTEGER NOT NULL,
  assets_remapped    INTEGER NOT NULL DEFAULT 0,
  note               TEXT DEFAULT ''
);
```
> 注意：4B′ 的 `migration_meta` 只有 `(version, applied_at, note)` 三列；若选择保留旧表而不改名，必须先 `ALTER TABLE ADD COLUMN` 四列，否则步骤 13 的 `INSERT` 会直接报错（06 已实测）。

### 4.3 失败自动还原（命令级）
```bash
sqlite3 backend/vocabflash.db "PRAGMA wal_checkpoint(TRUNCATE);"
cp migrations/_work/backups/copy-pre4c1.db backend/vocabflash.db
sqlite3 backend/vocabflash.db "PRAGMA integrity_check; SELECT COUNT(*) FROM words;"
```
## 5. POS 审计与保留方案（V3.3：定义可机器判定，含复合标签）

### 5.1 判定定义（实现即文档）
```python
WL   = {"n","v","vt","vi","adj","adv","prep","conj","pron","num","art",
        "int","interj","aux","abbr","pl","neg"}
ALIAS = {"a": "adj", "ad": "adv"}          # 库里 a./ad. 计 63 条，等义于 adj/adv
# 单个标签：前后不得紧邻字母，且必须以句点终止
simple = re.compile(r"(?<![A-Za-z])(" + "|".join(sorted(WL | set(ALIAS), key=len, reverse=True)) + r")\.(?![A-Za-z])")
# 复合标签：n&v. / n & v. / v&n. / n&vi. / adv&adj.  → 内部拆成多个标签
comp   = re.compile(r"\b([a-z]{1,4}(?:\s*&\s*[a-z]{1,4})+)\.", re.I)
```
- **leading**：`^\s*([^.]{1,24})\.` 取首个 token，归一化（去空格、小写、应用 ALIAS）后落在白名单即计入。
- **多 POS**：把 simple 与 comp **展开后**的标签集合去重，`size >= 2` 即为多 POS。
- **复合标签必须展开**：`n&v.` 明示两个词性，若整体当一个标签，会漏计 124 条（02 实测：词边界口径 4,455 vs 不展开 4,331）。

### 5.2 权威数字（V3.3 重算，取代 V3/V3.1/V3.2 全部旧值）
| 指标 | 数值 |
|---|---|
| leading 命中白名单（含 `a.`→adj、`ad.`→adv、复合） | **11,679 / 11,809（98.9%）** |
| 含 ≥2 种 POS（复合展开后） | **4,448（37.67%）** |
| lead token 种类 | **45 种原始写法**（去空格归一后 **42 种**；另 10 行无 token） |
| 无任何标签 | **8 条** |
| 标签数分布 | 0:8 / 1:7,353 / 2:3,366 / 3:861 / 4:188 / 5:31 / 6:2 |

> **勘误史**：V3 写 11,491/4,314（临时正则）；V3.2 写 11,629/4,331（未展开复合标签、未映射 a./ad.）；**以本节 11,679/4,448/8 为准**。02 两轮各指出一次，第三次口径已可完全复现（`_work/pos_audit_v3.json` 需按本节定义重生成）。

### 5.3 保留方案
1. `definition_full` = `words.meaning` **逐字**；验收 11,809/11,809 哈希一致。
2. `pos_tags` = 展开后的标签 JSON 数组（去重保序）。
3. `part_of_speech` = 首个标签（ALIAS 归一后）；`parse_status` ∈ {parsed, partial, unparsed}，**无标签的 8 条**才允许 `unparsed`。
4. 不自动把多 POS 记录拆成多 sense（37.67% 属语义判断，须 02 逐条判定）；`pos_tags` 已支持未来无损拆分。

## 6. ID 格式与增量稳定性（V3.2：可机器判定）

| 项 | 规格 | 校验 |
|---|---|---|
| `word_id` | `W` + **至少** 6 位十进制，超过 999,999 自然增长 | `^W\d{6,}$`（**不得**写 `^W\d{6}$`） |
| `sense_id` | `{word_id}-S` + **至少** 2 位，超过 99 自然增长 | `^W\d{6,}-S\d{2,}$` |
| `asset_id` | `ASSET-{word_id}-S{seq}-{REAL\|CARD\|AI}-v{n}` | `^ASSET-W\d{6,}-S\d{2,}-(REAL\|CARD\|AI)-v\d+$` |
| 编号性质 | **最小填充宽度**，不是固定长度 | 文档与代码同源定义 |
| 初始快照 | `legacy_id_map`（kind, old_id, new_id, record_id, migrated_at）全量落盘 | 行数 = 5,907 + 11,809 |
| 校验和 | `mapping_checksum`（record→word→sense 三元组）+ `word_lexeme_checksum` | 重跑必须相同 |
| 增量 | 只追加，不重排、不重用 | `sqlite_sequence('lexemes')` 单调 |
| 重跑 | `lexemes` 非空 → 只做校验模式 | checksum 不一致即中止 |

`asset_id` 方言必须唯一：4B′ 现有 `ASSET-W32925-01-CARD` 属旧方言（`-01-` 两位 seq、无版本号），迁移时按 §7 处理，不得让两套方言并存。

## 7. 幽灵资产处置（V3.2：二选一，均需书面授权，本轮不执行）

现状（副本实测）：`ASSET-W32925-01-CARD`，`word_id=32925`、`sense_id='SENSE-W32925-1'`、`file_path=migrations/_work/fake.png`（**文件不存在**）、`verdict=PASS`、`verification_status=verified`、`card_spec_json={}`；另有 1 行 `assets_card`、1 行 `asset_ingest_log`。

**为什么不能"顺手带过"**：
- 新身份下该记录的 `word_id=3`、`sense_id='W000003-S01'`；旧值 `32925` 超出新 lexemes 上限 5,907，`SENSE-W32925-1` 在新 senses 中不存在 → 直接搬运会产生双重违规（V3.1 未处理，08 实测 1 条悬挂 + FK 失败）。
- 它标着 `verified` 但文件不存在，等于**把测试值固化成事实**。

**方案 A（推荐）**：迁入隔离表
```sql
CREATE TABLE asset_quarantine (
  original_asset_id TEXT PRIMARY KEY, sense_id TEXT, word_id INTEGER,
  sha256 TEXT, file_path TEXT, payload_json TEXT,
  reason TEXT NOT NULL, evidence TEXT NOT NULL, quarantined_at TEXT NOT NULL);
```
同事务内：写入隔离行（`reason='file_missing'`，`evidence='fake.png 不存在（os.path.exists=false）'`）→ 删除 `assets`/`assets_card`/`asset_ingest_log` 三行 → `migration_meta.note` 记录计数。
**方案 B**：保留并重映射为 `W000003-S01`，`asset_file.file_exist=0`，批次报告标"不可核验"，且**不得保留 verified**。

两者均需你书面授权（08 不得自行删除正式资产）；未授权则迁移必须停在步骤 9 之前，不得提交。

## 8. 验收指标（V3.2）

| # | 指标 | 预期 | 状态 |
|---|---|---|---|
| V1 | `words` 行数 | 11,809 | ✅ 已验 |
| V2 | `words.id` 集合 | 完全相等 | ⏳ |
| V3 | 每记录一条词形映射 | 11,809 = distinct record_id | ⏳（dry-run 已证） |
| V4 | `(normalized,lang)` 唯一 | 0 重复；`lang` 全为 `'en'` 且非 NULL | ⏳（dry-run 0 冲突） |
| V5 | `sense_id` 独立 | `^W\d{6,}-S\d{2,}$`，无 `SENSE-W*` | ⏳ |
| V6 | `definition_full` = `words.meaning` | 11,809/11,809 逐行哈希一致 | ⏳ |
| V7 | POS 保全 | `pos_tags` 非空 ≥ 11,629；75 条无标签者 `parse_status='unparsed'` | ⏳ |
| V8 | **外键目标表正确** | 每子表 `foreign_key_list` 指向 `senses`（非 `*_4b_tmp`） | ⏳ |
| V9 | `foreign_key_check` | 0 违规（事务内判定） | ✅ 现库 0 |
| V10 | 触发器 | 类型守卫 3 + PASS 门禁 2 + 变体同语言 1；**触发器体中不得出现 `_4b_tmp`** | ⏳ |
| V11 | 索引 | 名称/唯一性/列一致；不得残留 `idx_*` 指向旧表 | ⏳ |
| V12 | `sqlite_sequence` | 无 `*_4b_tmp` 行；`words` 序列仍为 44,733 | ⏳ |
| V13 | 旧表数据保留 | 26 张旧表**逐表列名清单 + 行数 + 内容哈希**（名单见附录 A） | ⏳ |
| V14 | 图片路径 | `image_url` 逐行哈希不变（不做静态论证） | ⏳ |
| V15 | 幂等 | 重跑 checksum 相同、不插数据 | ⏳ |
| V16 | 回滚 | 事务内失败 → SIGKILL 级回滚实测通过；备份还原实测通过 | ✅ 实验 E/F |
| V17 | PRAGMA 时序 | FK OFF 在事务外、提交后恢复为 1 | ✅ 实验 A |
| V18 | 值级映射 | assets/asset_ingest_log/sense_evidence 的 sense_id 100% 命中新 senses | ⏳ |
| V19 | 备份可核验 | 备份 `integrity_check=ok` + sha256 记录 | ✅ 实验 F |

**附录 A：26 张旧表名单（V13 对账口径）**
`custom_questions, daily_stats, decks, exam_dates, grammar_seen, phrase_done, phrase_review, practice_sessions, practice_stats, review_state, rhythm_log, session_answers, session_cards, session_retry, speak_stats, study_sessions, synonym_done, translate_done, translate_log, tutorial_ex_done, tutorial_ex_records, tutorial_follow_done, tutorial_follow_records, vocab_notes, words, wrong_questions`
（= 副本 39 表 − 4B′ 新增 13 表；逐表记录 `COUNT(*)` + 关键列内容哈希）

## 9. 测试矩阵（V3.2）

| ID | 场景 | 预期 |
|---|---|---|
| T1 | 两层 staging | 11,809 / 5,907，0 冲突 |
| T2 | 输入逆序 | checksum 相同 |
| T3 | `may/AD/pacific` | 各 1 word_id、3/2/3 个 sense |
| T4 | 变体 3 组 | 独立 word_id + `lexeme_variants` inferred |
| T5 | 变体自关联 / 跨语言 | CHECK / 触发器拒绝 |
| T6 | `lang` 缺失 | NOT NULL 失败，不得默认 en |
| T7 | 事务内改 `PRAGMA foreign_keys` | no-op，仍拦截违规 |
| T8 | rename 副作用 | 触发器体被改写、索引名冲突、`sqlite_sequence` 跟随 |
| T9 | DROP 父表后再 RENAME | 报 `error in trigger …`，必须先 DROP TRIGGER |
| T10 | 值级 remap 缺失 | `foreign_key_check` 悬挂（反例） |
| T11 | 正确顺序 | 子表 FK 指向 `senses` |
| T12 | SIGKILL 中途 | 自动回滚，库完好（已实测） |
| T13 | 备份还原 | `integrity_check=ok`（已实测） |
| T14 | 重跑迁移 | 校验模式，checksum 相同 |
| T15 | 非 PASS 入库 | 被 `trg_assets_pass_only_ins` 拒 |
| T16 | NULL 全空行 | 被 `IS NOT` 门禁拒 |
| T17 | 已入库资产降级 | 被 `trg_assets_no_downgrade_upd` 拒 |
| T18 | 候选 REVISE | 进 `asset_candidates`，不阻塞审核流 |
| T19 | 同 sha 服务两个 sense | 允许（asset_file + UNIQUE(sense_id,asset_type,version)） |
| T20 | 同文件双类型 | 允许（v1）+ 类型守卫限定子表 |
| T21 | `assets.word_id` 错配 | 该列已删除，不可能发生 |
| T22 | 幽灵资产 | 按 §7 方案处理，不静默删除 |

## 10. 待人工决定项

1. `backend/app/data/translate_sentences.full-913.bak.json` 仍被 Git 跟踪 —— 按指示保留现状，仅列待决。
2. 幽灵资产处置方案 A（隔离表 + 删除）或 B（保留 + remap + 标不可核验）—— **需书面授权**，否则迁移不得提交。
3. 4,331 条多 POS 记录是否在 4C′-1 拆成多 sense（**建议不做**，留给 02 语义判断）。
4. 迁移窗口：必须先停写（停 uvicorn），需确认可接受的停机时长。
5. `assets.word_id` 删除后，若 01 侧报表需要该列，是否建视图 `assets_full`（建议建）。
6. 是否把 `asset_candidates` 纳入 4C′-1（08 认为必须，否则 4D 返工；我采纳）。
7. **`id_registry` 语义（08 第二轮仍判 OPEN）**：当前设计把 SQLite 三表（lexemes / word_lexeme / senses）当作唯一身份源，不建 JSON 登记。08 认为协议 §4ter 要求的"登记状态"（provisional / registered）在 V3 中无处表达，且 `TMP-` 前缀、`SENSE-W…` 旧格式在 DB 层没有任何拦截。**两个选项**：
   (a) 书面认定"DB 三表 == 登记表"，并在 `lexemes` 增加 `registry_status` 列（provisional/registered）+ CHECK 禁止 `TMP-` 进入正式资产；
   (b) 保留 `_state/id_registry.json` 作为 01 的审批记录（只记"谁批准了哪个 word_id"，不作身份源）。
   二者都需要你裁定，我不自行选择。
8. `assets_full` 视图是否建（08 建议建，用于暴露 word_id）。

---

## 11. V3.2 修订记录（逐条回应三份独立审查）

| 来源 | 发现 | 严重度 | V3.2 处置 |
|---|---|---|---|
| 02 | 两层 staging 三条规则可复现，但缺少 `first_record_id` 冲突规则、`display_form` 选取理由、变体 canonical 规则 | 中 | §2.2 补 canonical 规则；本表记录 |
| 02 | 「display_form 不一致 = 0」近乎恒真（取值即来自该记录） | 低 | 承认；改为陈述规则可复现性而非"验证" |
| 02 | `may` 组 display_form 取到小写，可能误导卡片 | 中 | 明确词卡显示取自 sense 所属记录，L1 仅规范形 |
| 02 | POS 数字不可复现（文档正则 ≠ 实跑正则） | **高** | §5 重定口径并**勘误** 11,491/4,314 → 11,629/4,331 |
| 02 | ID 格式作为"无歧义规格"不达标 | 中 | §6 增加正则与"最小填充宽度"定义 |
| 06 | 事务内 `PRAGMA foreign_keys=OFF` 是 no-op；V3.1 顺序跑不通 | **高** | §4 移到 BEGIN 之前；实验 A 实证 |
| 06 | 判定在 COMMIT 之后 → 无法回滚 | **高** | §4 全部检查移入事务内 |
| 06 | 未定义 4B′ 同名表/索引/触发器冲突 | **高** | §4.0 冲突预检 + §4.1 先改名/删索引/存 DDL |
| 06 | 缺 `legacy_id_map` DDL、`migration_meta` 列不足 | **高** | §4 建表清单补齐；meta 扩列 |
| 06 | 资产值级重映射缺失（旧 sense_id 直搬 → 悬挂） | **高** | §4 步骤 9 明确 remap；实验 C 反例 |
| 06 | 触发器体被 rename 改写、索引名不释放、序列跟随 | 中 | §3.2 三项实测；§4 步骤 3/11 处置 |
| 06 | E3 归因混淆（2×2 因子） | 中 | §3.1 补 2×2，并**修正 06 的归因**（组合条件，非单因子） |
| 06 | E5 只是 Python raise，强度不足 | 中 | 新增 SIGKILL 真杀进程实验（§3.6） |
| 06 | V12 "26 张旧表"无名单 | 中 | §8 附录 A 列出 26 张表名 |
| 06 | 备份未实测 | 中 | §3.7 实测 `integrity_check=ok` |
| 08 | `UNIQUE(sense_id,sha256,version)` 与 `UNIQUE(word_id,sense_id,asset_type,version)` 语义相反 | **高** | §1.6(c) 统一为 `UNIQUE(sense_id,asset_type,version)` |
| 08 | PASS 门禁既堵死审核流又能被 NULL/UPDATE 绕过 | **高** | §1.6(b) 新增 `asset_candidates`；§1.6(d) 门禁 `IS NOT` + 防降级 |
| 08 | `asset_ingest_log` 与 `assets` 幂等键不同维 | **高** | §1.6(e) 同维 + result 列 + 同事务 |
| 08 | `assets.word_id` 可与 sense 归属不一致 | **高** | §1.6(c) 删除该列 |
| 08 | `asset_file` 无法表达多路径、缺 file_format | 中 | §1.6(a) 拆 `asset_file_path`，补 `file_format` |
| 08 | `source_type` 与 `asset_type` 可背离 | 中 | §1.6(c) 删除 `source_type` |
| 08 | 幽灵资产直搬会 FK 失败/悬挂 | **高** | §7 两方案 + 授权前置 |
| 08 | `id_registry` 缺失问题仍在（形式变了） | 阻塞 | §10 列为待裁定；DB 为唯一身份源的设计不变 |

**仍未闭合（不在本轮能力范围）**：幽灵资产处置需授权；停机窗口需你确认；生产迁移未执行。
### 11.1 V3.3 修订（第二轮 delta 复审后，三份均 ACCEPT_WITH_CONDITIONS）

| 来源 | 条件 | 处置 |
|---|---|---|
| 06 | 名称冲突只解了 3/9 张表；步骤 4 与 10 重复建 assets；步骤 12 断言与 `*_4b_tmp` 冲突 | §4.0 列出 **9 张**待改名表；§4.1 建表**只做一次**；步骤 12 改为"不得存在引用 `*_4b_tmp` 的对象" |
| 06 | `legacy_id_map` 无 DDL、`migration_meta` 缺列 → 步骤 13 必报错 | §4.2 给出两张表完整 DDL + 旧表 ALTER 说明 |
| 06 | 备份未算 sha256、`copy-base.db` 不存在 | §4.0 改为三份备份并各记 sha256 + integrity_check；§4.3 给命令级还原 |
| 08 | `asset_ingest_log.sha256` 的 FK 让"被拒候选"无法落日志 | 改为 `sha256`/`asset_id`/`version` 可空 + `CHECK(result='rejected' OR 三者非空)` + `reason` 列 |
| 08 | `asset_file_path` 缺 CHECK / canonical 唯一 / `source_record_id` 无 FK | 见 §1.6(a)（待补：`is_canonical` 唯一索引、`source_record_id` FK 到 words） |
| 02 | 复合标签 `n&v.` 未展开，漏计 124 条；`a./ad.` 63 条被误判 unparsed | §5.1 明确"复合展开 + ALIAS 映射"；**数字再勘误为 11,679 / 4,448 / 无标签 8 条** |
| 02 | "36 个观察值"不可复现 | 改为 45 种原始写法 / 42 种归一后 |
| 02 | 恒真校验项仍在 | §1.1 与 §2.2 已改写为"规则即保证"，不再当校验 |
| 02 | `lexeme_variants` 缺"一变体一 canonical"与环检测 | 加 `UNIQUE(variant_lexeme_id)`；环检测列 §10 待办 |
| 08 | `id_registry` 仍 OPEN | §10 第 7 项，两选项待裁定 |



## 12. 证据索引

| 文件 | 用途 |
|---|---|
| `migrations/fk_rename_lab_v2.py` + `_work/fklab_v2/result.json` | rename/FK/触发器/索引/序列/杀进程/备份 六组实验 |
| `migrations/_work/staging_dryrun_v3.json` | 两层 staging 与 checksum |
| `migrations/_work/pos_audit_v3.json` | POS 权威口径与分布 |
| `docs/reviews/4c1-v3/out-0{2,6,8}.txt` | 三份独立审查原文 |

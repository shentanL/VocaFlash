# PHASE4C-1-MIGRATION-DESIGN.md — 四层身份模型迁移设计（设计稿，未实施）

日期：2026-11-04　　项目根：`D:\VocaFlash-完整可运行版-20260906\VocaFlash`
**状态：仅设计。本轮未执行任何 schema 迁移、未修改生产库、未修改 4B′ 副本。**
验收依据：人工裁定的四层身份模型（word_id / record_id / sense_id / asset_id）与七条硬性规则。

---

## 1. 目标（Definition of Done）

| # | 目标 | 判定方式 |
|---|---|---|
| 1 | `word_id` 为独立词形身份，不再等于 `words.id` | `lexemes.lexeme_id` 存在且 `MIN(word_id)≠MIN(record_id)` 可区分 |
| 2 | `words.id` 仅作 deck 记录身份，11,809 条全部保留 | `COUNT(*)=11809` ∧ id 集合与迁移前完全相等 |
| 3 | `sense_id` 不由 `words.id` 派生 | 正则 `^W\d{6}-S\d{2}$` 且与 `record_id` 无算术关系 |
| 4 | 同词形跨 deck 共享 `word_id`，义项**不**自动合并 | 3 条 deck 记录的词形 → 1 个 word_id + 3 个 sense |
| 5 | 原图片 URL / 命名体系不变 | `image_url` 逐行哈希不变 |
| 6 | 无法判定的历史义项标 `UNKNOWN` | `identity_status='UNKNOWN'` 覆盖率 100%（首版） |
| 7 | 迁移可重跑、可回滚、可审计 | 重跑 checksum 一致；回滚脚本可还原 |

## 2. 目标 Schema（4C′-1 全新建表，不 ALTER 现有业务表）

> 以下为**目标态 DDL**。实施时在副本上建 `*_v2` 表，校验通过后再一次性 rename 覆盖 4B′ 的临时表（4B′ 的 `senses` 与 `word_lexeme` 语义错误，必须整体替换，不能原地改）。

### 2.1 lexemes（词形身份 L1）
```sql
CREATE TABLE lexemes_v2 (
  lexeme_id    INTEGER PRIMARY KEY AUTOINCREMENT,     -- ← word_id
  normalized   TEXT NOT NULL,                          -- 见 §2.6 归一化函数输出
  lang         TEXT NOT NULL DEFAULT 'en',
  display_form TEXT NOT NULL,                          -- 首见原始拼写（保留大小写，如 'May'/'X-ray'）
  first_record_id INTEGER NOT NULL,                    -- 首见记录，便于回溯（不参与唯一键）
  has_proper_noun INTEGER NOT NULL DEFAULT 0,          -- 曾出现首字母大写形式
  norm_version TEXT NOT NULL,                          -- 归一化函数版本，改规则可整体重算
  first_seen   TEXT NOT NULL,
  UNIQUE(normalized, lang)
);
```
- `UNIQUE(normalized, lang)` 而非 `normalized` 单列：为未来多语种留位（否则 `a`/`i` 这类单字符词跨语种必碰撞，库内已有 6 个单字符词条）。
- `norm_version`：归一化规则一旦升级（如加 NFKC/casefold），可定位哪些词形需重算。
- `display_form` + `has_proper_noun`：15 组大小写折叠中，`May/may`、`AD/ad`、`Pacific/pacific` 的显示与语义分叉有落点。

### 2.1b lexeme_variants（正字法变体，替代"自动折叠"）
```sql
CREATE TABLE lexeme_variants (
  variant      TEXT PRIMARY KEY,                      -- 'world-wide'
  lexeme_id    INTEGER NOT NULL REFERENCES lexemes_v2(lexeme_id),
  variant_type TEXT NOT NULL CHECK (variant_type IN ('hyphen','apostrophe','case','space')),
  evidence_status TEXT NOT NULL DEFAULT 'inferred'
                   CHECK (evidence_status IN ('source_confirmed','inferred','uncertain')),
  note         TEXT DEFAULT ''
);
```
**为什么不用字符串折叠**：折叠 `world-wide → worldwide` 能合上 3 组变体，但同样的折叠会把 `March/march`、`US/us` 合错。用表显式绑定，两种情形都能表达，且可审计。

### 2.2 word_lexeme（L2 → L1 映射）
```sql
CREATE TABLE word_lexeme_v2 (
  record_id INTEGER PRIMARY KEY REFERENCES words(id),  -- L2：words.id，一记录一映射
  word_id   INTEGER NOT NULL REFERENCES lexemes_v2(lexeme_id),
  deck_id   INTEGER NOT NULL,
  UNIQUE(record_id)
);
CREATE INDEX idx_wl_word ON word_lexeme_v2(word_id);
```
- 主键落在 `record_id`：从结构上保证「一条历史记录恰好一条词形映射」（验收指标）。
- 列名不再叫 `word_id` 去承载记录身份（4B′ 的命名歧义就此消除）。

### 2.3 senses（义项身份 L3）
```sql
CREATE TABLE senses_v2 (
  sense_id          TEXT PRIMARY KEY,                  -- 'W000123-S02'
  word_id           INTEGER NOT NULL REFERENCES lexemes_v2(lexeme_id),
  sense_seq         INTEGER NOT NULL,
  part_of_speech    TEXT DEFAULT '',
  definition_en     TEXT DEFAULT '',
  definition_zh     TEXT DEFAULT '',
  definition_full   TEXT DEFAULT '',
  semantic_type     TEXT CHECK (semantic_type IN ('concrete','action','abstract','mixed')),
  photoability      TEXT CHECK (photoability IN ('high','medium','low','not_applicable','unknown')),
  photoability_basis TEXT DEFAULT '',
  evidence_status   TEXT CHECK (evidence_status IN ('source_confirmed','inferred','uncertain','unavailable')),
  identity_status   TEXT NOT NULL DEFAULT 'UNKNOWN'
                    CHECK (identity_status IN ('UNKNOWN','CONFIRMED','MERGED')),
  status            TEXT NOT NULL DEFAULT 'active',
  origin            TEXT NOT NULL DEFAULT 'legacy_per_record',
  created_at        TEXT NOT NULL,
  UNIQUE(word_id, sense_seq)
);
CREATE INDEX idx_senses_word ON senses_v2(word_id);
```
- **`sense_id` 由 `lexeme_id` 派生，与 `words.id` 完全无关**（规则 4）。
- **`part_of_speech` 必须解析回填**：4B′ 回填时留空，而 11,515/11,809 条 `words.meaning` 带词性前缀（`n.` / `adj.` / `prep.` …）。06 审查实测 `part_of_speech` 空 11,809/11,809 → **这是 4B′ 的隐性数据损失，4C′-1 必须修复**：用 `^(n|v|adj|adv|prep|conj|pron|num|art|int|aux)\.` 解析出首个词性写入，解析不到则留空并标 `evidence_status='uncertain'`。
- `identity_status='UNKNOWN'`：历史义项默认独立、待未来证据判定（规则 7）。
- 同一词形下多义项由 `sense_seq` 区分，不合并。

### 2.4 sense_records（L3 ↔ L2 多对多）
```sql
CREATE TABLE sense_records (
  sense_id  TEXT NOT NULL REFERENCES senses_v2(sense_id),
  record_id INTEGER NOT NULL REFERENCES words(id),
  relation  TEXT NOT NULL DEFAULT 'source'
            CHECK (relation IN ('source','merged_from','evidenced_by')),
  PRIMARY KEY (sense_id, record_id)
);
```
- 首版：每条历史 sense 关联 1 条 record（`relation='source'`），共 11,809 行。
- 未来义项合并时，被合并方记录以 `merged_from` 挂到保留义项上——**不删除任何记录**。

### 2.5 legacy_id_map（审计与回滚）
```sql
CREATE TABLE legacy_id_map (
  kind        TEXT NOT NULL CHECK (kind IN ('lexeme','sense')),
  old_id      TEXT NOT NULL,          -- 'bank' / 'SENSE-W32925-1'
  new_id      TEXT NOT NULL,          -- 'W000123' / 'W000123-S01'
  record_id   INTEGER,
  migrated_at TEXT NOT NULL,
  PRIMARY KEY (kind, old_id)
);
```
- 显式保留旧↔新身份映射，满足「可审计、可回滚」，也便于人工抽查。

## 2.6 归一化函数（唯一实现 + 版本号）

**规则不能留在 SQL 层**：SQLite `lower()` 只处理 ASCII、没有 NFKC。当前 11,809 条全 ASCII，所以 SQL 与 Python 结果恰好一致；一旦出现 `é / İ / ß / ﬁ`，两边会分叉。

```python
# backend/app/core/word_identity.py（4C′ 实施时新建；本轮未创建）
import re, unicodedata
NORM_VERSION = "norm-v1-nfkc-casefold"

def normalize_word(s: str) -> str:
    s = unicodedata.normalize("NFKC", (s or "").strip())
    s = s.replace("\u2019", "'").replace("\u2018", "'").replace("`", "'")
    s = re.sub(r"\s+", " ", s)
    return s.casefold()          # 不是 lower()：casefold 能处理 ß→ss、İ→i̇
```
- 当前数据下该函数输出与 `lower(trim())` **逐行一致**（0 差异，已由 02 双实现验证），因此 5,907 不变。
- `norm_version` 写入 `lexemes_v2`，改规则时可整体重算并比对 checksum。

## 3. 确定性 ID 分配（禁止 RANK 漂移）

**问题**：`RANK()`/`ROW_NUMBER()` 的结果依赖查询计划与输入顺序，重跑可能移位。

**方案：有序插入 + AUTOINCREMENT + 映射校验和**

1. **lexeme_id**：先在 Python 侧用 §2.6 的函数算出 `_stage_norm(record_id, normalized, display_form, proper)`，再按 `normalized` 二进制升序一次性插入
   ```sql
   INSERT INTO lexemes_v2(normalized, lang, display_form, first_record_id,
                          has_proper_noun, norm_version, first_seen)
   SELECT normalized, 'en', display_form, first_record_id, proper, :norm_version, :now
   FROM _stage_norm
   ORDER BY normalized COLLATE BINARY;
   ```
   → 同一输入集合必得同一 id 序列（1..5,907）。用 Python 而非 SQL 计算 key，保证与运行时完全同源。
2. **sense_id**：每个词形内，其记录按 `(deck_id, record_id)` 升序编号
   ```sql
   INSERT INTO senses_v2(sense_id, word_id, sense_seq, definition_full, ...)
   SELECT printf('W%06d-S%02d', wl.word_id, ROW_NUMBER() OVER (
              PARTITION BY wl.word_id ORDER BY words.deck_id, wl.record_id)) ...
   ```
   这里 `ROW_NUMBER()` **只用于词形内部序号**，其输入由 `(deck_id, record_id)` 完全确定 → 结果确定，不随查询计划漂移。
3. **校验和**：插入完成后计算
   ```
   checksum = sha256( "\n".join(sorted(f"{record_id}:{word_id}:{sense_id}")) )
   ```
   写入 `migration_meta.mapping_checksum`。**重跑时先算 checksum，与既有值比对；不一致立即中止**（说明输入或规则变了），绝不静默覆盖。
4. **增量扩展**：未来新增词形一律追加新 id，**永不重排、永不重用**（AUTOINCREMENT 保证）。

### 3.5 确定性验证（内存 dry-run，未写库）

用真实 11,809 行数据在内存中跑上述算法两次，第二次把输入行序**完全倒置**：

| 项 | 结果 |
|---|---|
| 词形数 | 5,907 |
| `mapping_checksum`（正序） | `c80e8a16c6acc86f671ae3c614faaa2a50e2f7e026ef64e7d7ce71eb92a650f7` |
| `mapping_checksum`（逆序） | **同上** |
| 映射 / 三元组是否一致 | **一致** |
| record 覆盖 | 11,809（无遗漏、无重复） |
| sense_id 唯一 | 11,809 |
| `sense_id` 中含 `record_id` 数字串的条数 | **0** |
| `word_id == record_id` 的记录数 | **0 / 11,809**（身份彻底分离） |
| 词形最大 sense 数 | 3 |

→ 证明编号**不依赖输入顺序**，满足"可重复、可审计、重跑不漂移"。

## 4. 迁移步骤（在副本上执行，逐步可中断）

| 步 | 动作 | 失败处理 |
|---|---|---|
| 0 | `git tag pre-4c-migration`；用 `sqlite3.backup()` 生成 `copy-pre4c1.db` 与 `copy-base.db`（双备份） | 中止 |
| 1 | `BEGIN IMMEDIATE`（全迁移单事务） | 自动回滚 |
| 2 | 建 `lexemes_v2 / word_lexeme_v2 / senses_v2 / sense_records / legacy_id_map` | 回滚 |
| 3 | 按 §3 顺序灌 `lexemes_v2`，再灌 `word_lexeme_v2` | 回滚 |
| 4 | 灌 `senses_v2`（每记录 1 义项，`origin='legacy_per_record'`, `identity_status='UNKNOWN'`） | 回滚 |
| 5 | 灌 `sense_records`（relation='source'） | 回滚 |
| 6 | 灌 `legacy_id_map` | 回滚 |
| 7 | 计算并写入 `mapping_checksum`；`PRAGMA user_version=2` | 回滚 |
| 8 | 运行 §6 全部校验 SQL；任一不过 → `ROLLBACK` | 回滚 |
| 9 | 校验通过才 `COMMIT`；随后 rename：`senses→senses_4b_tmp`、`senses_v2→senses` 等（同一事务内） | 回滚 |
| 10 | 清除 4B′ 遗留幽灵资产 `ASSET-W*-CARD`（`file_path=migrations/_work/fake.png` 实际不存在，却标 `PASS+verified`），写入 `migration_meta.note` 留痕 | — |
| 11 | `PRAGMA foreign_key_check` + `quick_check` + 计数快照 → 写 `migration_meta` | — |

**关键**：`assets` 因 FK 指向 `senses(sense_id)`，rename 期间外键必须 `PRAGMA legacy_alter_table` 或先禁用 FK（`PRAGMA foreign_keys=OFF` 仅限本事务），事务结束前恢复 `ON` 并跑 `foreign_key_check`。

## 5. 回滚策略

| 层级 | 手段 |
|---|---|
| 事务内失败 | `ROLLBACK`，库回到迁移前状态（结构+数据） |
| 提交后发现语义错误 | 用 `copy-pre4c1.db` 整库回滚（校验和已记录），并保留 `legacy_id_map` 供对账 |
| 单表回滚 | rename 反向（`senses_v2→senses_4b_tmp` 逆操作）+ 重灌 |
| 审计 | `migration_meta`（版本、时间、checksum）+ `legacy_id_map`（全量映射） |

**不删除**任何 4B′ 表，只 rename 为 `*_4b_tmp`，保留可追溯。

## 6. 验收指标（每项均有可执行 SQL）

| # | 指标 | 预期 | SQL 要点 |
|---|---|---|---|
| V1 | 历史 words 记录数 | 11,809 | `SELECT COUNT(*) FROM words` |
| V2 | words.id 集合不变 | 完全相等 | 迁移前后 `GROUP_CONCAT(id)` 或临时表 `EXCEPT` 双向为空 |
| V3 | 每记录恰好一条词形映射 | 0 例外 | `COUNT(*)=11809` ∧ `COUNT(DISTINCT record_id)=11809` |
| V4 | 词形唯一 | 0 重复 | `SELECT normalized,COUNT(*) ... HAVING >1` 为空 |
| V5 | sense_id 独立 | 0 派生 | `sense_id GLOB 'SENSE-W*'` 为 0；且 `sense_id` 不含 record_id 数值 |
| V6 | sense_records 无孤立 | 0 | `LEFT JOIN senses/words ... WHERE NULL` 为空 |
| V7 | FK 完整性 | 0 违规 | `PRAGMA foreign_key_check` |
| V8 | 类型守卫触发器 | 3 个有效 | `sqlite_master` + 插入反例应被拒 |
| V9 | 图片路径不变 | 11,809 行哈希相同 | `image_url` 逐行 `sha256` 对比 |
| V10 | 业务表未被改写 | 行数/校验和相同 | 26 张旧表计数与 `review_state` 校验和 |
| V11 | 重跑幂等 | checksum 相同 | 重跑 → 比对 `mapping_checksum` |
| V12 | 回滚可验证 | 还原后 V1–V10 复现 | 用备份库跑同套 SQL |

## 7. 测试矩阵

| ID | 场景 | 输入 | 预期 |
|---|---|---|---|
| T1 | 并发两进程迁移 | 同时启动 | 后到者因 `BEGIN IMMEDIATE` 锁等待/失败，不产生双份 id |
| T2 | 迁移中途 kill | 步骤 5 后强杀 | 库无半成品（事务未提交），重跑成功 |
| T3 | 重跑 | 二次执行 | checksum 相同，行数不变，无重复 |
| T4 | 规则被改（人为改归一化） | 二次执行 | checksum 不一致 → 中止并报错 |
| T5 | 新增词形增量 | 插入 1 个新词 | 追加新 id，历史 id 不变 |
| T6 | 义项不合并 | `can`（3 deck 3 释义） | 3 个 sense，1 个 word_id |
| T7 | 大小写碰撞 | `may/May` | 同 word_id，2+ sense，`has_proper_noun=1` |
| T8 | sense_id 独立性 | 任意词 | `sense_id` 不含 `record_id`，且不由 words.id 生成 |
| T9 | 图片路径 | 抽查 100 行 | `image_url` 未变 |
| T10 | 回滚 | 事务内注入错误 | 完全还原 |
| T11 | 触发器仍生效 | 给词卡资产插实拍行 | 被 `trg_real_photo_guard` 拒绝 |
| T12 | FK 开启 | 每连接 `PRAGMA foreign_keys=ON` | 违规插入被拒 |

## 8. 未在设计中解决、需人工裁定的点

1. **真同形异义（3 组，必须裁定）**：`May/may`（五月 vs 情态动词）、`AD/ad`（公元 vs 广告）、`Pacific/pacific`（太平洋的 vs 和平的）。当前规则会把它们压进同一 `word_id`。
   - 选项 A：接受合并，靠 L3 义项拆分（`word_id` 只表示拼写）。
   - 选项 B：为这 3 组拆出独立 `word_id`（基数 5,907 → 5,910）。
   - **建议 A**（`word_id` 定义为拼写身份，词位差异交给 sense），但必须写进协议，且 02 认为这属于「L1 是否等于词位」的定义空白，**须由 01 裁定**。
2. **正字法变体（3 组）**：`world-wide/worldwide`、`good-bye/goodbye`、`hard-working/hardworking`。**建议不折叠**，用 `lexeme_variants` 显式登记 `variant_type='hyphen'`、`evidence_status='inferred'`，待词典 headword 证实后可合并。
3. **专有名词**：15 组大小写碰撞中 12 组是噪声（可安全折叠），`God/god` 边界，3 组同形异义见上。**建议合并 + `has_proper_noun=1`**。
4. **语言维度**：当前单语，`UNIQUE(normalized, lang)` 已留位；是否本轮就填 `lang` 需裁定（建议填 `'en'`）。
5. **未来义项合并审批流**：只留 `sense_records.relation='merged_from'` 结构位，流程属 4D′+。

## 9. 与 4B′ 的差异（必须替换，不能叠加）

| 4B′ 现状 | 问题 | 4C′-1 处理 |
|---|---|---|
| `lexemes.lexeme_key TEXT PK` | 无整数身份，无法承载 word_id | 替换为 `lexemes_v2.lexeme_id` |
| `word_lexeme.word_id = words.id` | 列名与语义错位 | 替换为 `word_lexeme_v2.record_id` |
| `senses.word_id = words.id` | 义项挂在记录而非词形（违反 B 方案） | 替换为 `senses_v2.word_id = lexeme_id` |
| `sense_id='SENSE-W<words.id>-1'` | **直接派生自 words.id**（违反硬性规则 4） | 替换为 `W%06d-S%02d` |
| 缺 `sense_records` / `legacy_id_map` | 无 provenance、无审计 | 新增 |

**结论**：4B′ 的 3 张表（lexemes / word_lexeme / senses）在 4C′-1 中是**重建**，不是 ALTER。

### 9.1 资产表：不是"可原样保留"（08 审查推翻我的初稿结论）

| 4B′ 设计 | 问题（08 实测/推演） | 4C′-1 处置 |
|---|---|---|
| `assets UNIQUE(sha256)`（全局唯一） | 全量哈希实测：10,399 个文件只有 **4,617 种内容**、**1,879 个重复组**、最大一组 **122 张同图**。同一张图要服务多个词/义项时，全局唯一键必然拒绝 | 改为 `asset_file(sha256 PK, file_path, bytes, width, height)` 去重表 + `assets UNIQUE(sense_id, sha256)`；同图多词共享 `asset_file`，不复制文件 |
| `asset_ingest_log UNIQUE(task_id,sense_id,sha256)` vs `assets UNIQUE(sha256)` | 两处幂等口径不同：log 认为"换 sense 是新任务"，assets 认为是重复 → 判定打架 | 统一为 `(sense_id, sha256)` 维度，log 增加 `asset_id` 外键指向已存在资产 |
| `asset_id` 生成规则 | 4B′ 无硬规则，三个脚本三种方言 | 固定为 `ASSET-{word_id}-S{sense_seq:02d}-{REAL|CARD|AI}-v{n}`，由 08 服务唯一生成 |
| 缺少"非 PASS 不得入库"的数据库级约束 | 目前只靠应用层；4B′ 副本里已出现 `verdict=PASS, verification_status=verified` 但**文件不存在**的幽灵资产（我 4B′ 测试留下的） | 增加 `BEFORE INSERT ON assets WHEN NOT (NEW.verdict='PASS' AND NEW.verification_status='verified') → RAISE(ABORT)`；4C′-1 步骤 10 清除幽灵资产并记录 |

**资产 3 张子表（`assets_real_photo` / `assets_card` / `assets_ai`）可保留**，其结构不受身份模型影响。

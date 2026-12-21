# PHASE4B-PRIME-REPORT.md — 现有系统兼容与增量迁移

日期：2026-11-04　　项目根：`D:\VocaFlash-完整可运行版-20260906\VocaFlash`
**正式生产数据库未被修改**（证据见 §16）。全部迁移只在独立副本上执行。

---

## 1. 实际数据库结构（VERIFIED）

只读打开 `backend/vocabflash.db`，读取 `sqlite_master` 与全部 `PRAGMA`：

| 项 | 实测值 |
|---|---|
| 用户表 | **26 张** |
| `sqlite_sequence` | 1 张（SQLite 内部表） |
| 合计对象 | **27**（这就是"27 vs 26"差异的全部原因） |
| 索引 | 4 个：`idx_words_deck`、`idx_practice_stats_qd`、`idx_speak_stats_date`、`idx_wrongs_mastered` + 2 个 UNIQUE 自动索引 |
| 视图 | **0** |
| 触发器 | **0**（本轮新增 3 个，只在副本） |
| 外键声明 | **0 条**（库内无任何 FK；`PRAGMA foreign_keys=0`） |
| `journal_mode` | `wal`，`wal_autocheckpoint=1000`，WAL 文件 8,347,152 B |
| `user_version` | **0**（无迁移版本机制） |
| `schema_version` | 80 |
| `page_count` / `freelist` | 2529 / 0 |

**words.id 定义（原样）**：`id INTEGER PRIMARY KEY AUTOINCREMENT`，范围 32925–44733，`sqlite_sequence=44733`。
**words 唯一约束**：`UNIQUE(deck_id, word)`（`sqlite_autoindex_words_1`）。实测 `(deck_id,word)` 重复组 = **0**。

## 2. "27 张表 vs db.py 26 张"的差异解释（VERIFIED）

- `db.py` 里 `CREATE TABLE IF NOT EXISTS` 共 **26** 条 → 与实际 26 张用户表**逐一比对，双向差集为空**（`DDL有/库无=[]`、`库有/DDL无=[]`）。
- 第 27 个对象是 SQLite 为 `AUTOINCREMENT` 自动维护的 `sqlite_sequence`，不是业务表。
- **结论**：此前"27 vs 26 不一致"是统计口径问题（把内部表算进业务表），**不存在结构漂移**。

## 3. words.id 兼容设计（含 1 项需你裁定的协议冲突）

**映射规则（已实现于迁移脚本）**：协议 `word_id` ↔ DB `words.id`，适配层输出 `"W{id}"`（如 `W32925`）；DB 继续用整数主键分配，**不新建任何 ID Registry JSON**。

- 新词创建：01 审批（流程层），**ID 由 SQLite AUTOINCREMENT 分配**（存储层）；02 只提词义与义项建议，不触碰 ID。
- 已有 11,809 个 `words.id` **全部保持不变**（副本全量集合比对：`True`）。
- 历史记录兼容：`review_state` / `session_cards` / `session_answers` 等全部按原 `word_id` 关联，未改一行。

> ⚠️ **协议冲突（必须你裁定）**：PROTOCOL §4ter 规定「同一归一化词形永远对应同一 `word_id`」。但现有库以 **deck 为维度**存储：`lower(trim(word))` 归一后，**11,809 行只对应 5,907 个词形**（3,787 个词跨 deck 重复，如 `bank` 在中考/专升本/四级各一行、三个不同 id）。
> - **选项 A**：`word_id = "W{words.id}"`（按行）。实现零成本，但**违反 §4ter 跨 deck 同一性**，须修订协议 §4ter 明确"词身份 = (deck, 归一化词形)"。
> - **选项 B**：`word_id` 提升到词形级（`lexemes` 表已建好，5,907 条），`words.id` 降为存储行号。**符合 §4ter**，但 `senses` 需挂在词形级而非行级（当前 11,809 条 legacy sense 需在 4C′ 重建）。
> - 已按你的授权**未改协议**，两条路都留了数据结构支撑（`lexemes` + `word_lexeme` 已建）。
> - **建议 B**：资产尚未入库，现在切换成本最低；延迟到有资产后再改需重建 `assets` 关联。

## 4. 新增表结构（副本已建，13 表 + 3 触发器）

| 表 | 作用 | 关键约束 |
|---|---|---|
| `lexemes` | 词形归组 | `lexeme_key PK`、`normalized UNIQUE` |
| `word_lexeme` | 行 ID ↔ 词形 | `word_id PK`（= words.id，不自增）、FK→lexemes |
| `senses` | 义项（§2） | `UNIQUE(word_id, sense_seq)`、`semantic_type`/`photoability`/`evidence_status` 全部 CHECK |
| `sense_evidence` | 词典证据（§8） | FK→senses |
| `assets` | 资产主表 | `UNIQUE(word_id,sense_id,asset_type,version)`、**`UNIQUE(sha256)`**、`verdict`/`verification_status` CHECK |
| `assets_real_photo` | 实拍授权元数据 | 6 字段：license_name/url、commercial_use、modification、redistribution、license_status、rights_status |
| `assets_card` | 词卡元数据 | spec_version、card_spec_json、font/icon license、display_truncated（**无实拍授权字段**） |
| `assets_ai` | AI 元数据 | model、generation_task_id、prompt、negative_prompt、seed、fallback_reason、upstream_failure_receipt_json |
| `asset_ingest_log` | 入库幂等 | `UNIQUE(task_id, sense_id, sha256)` |
| `task_state` | 状态机（§5.1） | `status` CHECK 11 态，含 `HUMAN_REJECTED` |
| `batch_reports` | 批次报告（§15bis） | `batch_id PK` |
| `legacy_enum_map` | 历史枚举映射 | 4 条种子数据 |
| `migration_meta` | 迁移版本 | + `PRAGMA user_version=1` |

**新增 3 个类型守卫触发器**（本轮实测发现的设计缺口）：`trg_real_photo_guard` / `trg_card_guard` / `trg_ai_guard` —— 阻止"词卡资产被写入实拍授权字段"。**这是我第一版 schema 的缺陷，测试 D 项抓出后已修复**（详见 §12）。

## 5. 历史策略枚举映射（VERIFIED）

| 历史值 | 协议值 | 现存行数 |
|---|---|---|
| `pixabay` | `REAL_PHOTO` | 5,464 |
| `pixabay_search` | `SCENE_SEARCH` | 3,909 |
| `icon_or_card` | `PROGRAMMATIC_CARD` | 737 |
| `ai` | `AI_GENERATION` | 136 |
| NULL/空 | 无映射 | 1,563 |

读写边界：历史值**一字未改**；读取经 `legacy_enum_map` 适配；新写入必须用协议值；`either` 不存在于映射表；无法映射的值**静默转换被禁止**——适配层应记录到失败清单（当前 1,563 条空值即属"无法映射"，已计数，未转换）。

## 6. 图片资源差异（VERIFIED，全量哈希复算）

| 项 | 数值 |
|---|---|
| DB 引用图片 | **10,246** |
| 实际文件 | **10,399** |
| 缺失文件 | **0** |
| 孤立文件 | **153**（如 `35327.jpg`、`35421.jpg`） |
| 重复图片 | **1,879 组**（同尺寸组内 sha256 相同；7,873 个文件参与哈希） |
| 总容量 | 390.8 MB |
| 格式 | jpg 9,662 + png 737（png 全为 `_card.png` 词卡） |

本轮**未删除、未重命名、未移动任何图片**。153 个孤立文件与 1,879 组重复图**只登记不处理**，待你批准后再定策略。

## 7. 新增代码清单

| 文件 | 大小 | 说明 |
|---|---|---|
| `migrations/migrate_4b.py` | 10,888 B | 副本创建（sqlite backup API）+ DDL + 回填 + 校验 |
| `migrations/test_4b_new_tables.py` | 4,830 B | 首版验证脚本（保留作缺陷证据，**已知其 SAVEPOINT 用法有误**） |
| `migrations/test_4b_new_tables_v2.py` | 4,910 B | 修正版验证（SAVEPOINT 隔离 + 类型守卫） |

**未修改任何既有源代码**；`backend/app/`、`backend/tools/`、`frontend/` 一字未动。

## 8. 迁移脚本清单与执行方式

```bash
# 1) 生成副本并迁移（唯一入口，绝不指向生产库）
migrations/migrate_4b.py --src backend/vocabflash.db \
    --dst migrations/_work/vocabflash.copy.db --apply
# 2) 新功能验证
migrations/test_4b_new_tables_v2.py
```
副本创建用 **`sqlite3.Connection.backup()` 官方 API**（正确处理 WAL 与未 checkpoint 事务），不是文件复制。

## 9. 副本迁移前后对比

| 指标 | 迁移前（生产） | 迁移后（副本） |
|---|---|---|
| 用户表 | 26 | **39**（+13） |
| 触发器 | 0 | **3** |
| `words` 行数 | 11,809 | **11,809** |
| `words.id` 集合 | 32925–44733 | **完全相同** |
| 新增 `lexemes` | — | 5,907 |
| 新增 `word_lexeme` | — | 11,809 |
| 新增 `senses`（legacy 回填） | — | 11,809（`origin=legacy`, `photoability=unknown`, `evidence_status=inferred`） |
| 外键违规 | — | **0** |
| `quick_check` | ok | **ok** |
| `user_version` | 0 | **1** |

## 10. 29 个原有测试结果（基线）

```
pytest tests -q  →  370 passed, 1 skipped, 0 failed  (exit 0)
```
测试夹具全部使用临时库（`test_db.py` 用 `tempfile`；全库 grep **0 处**引用 `vocabflash.db`），未污染生产库——已用生产库 size+mtime 前后比对确认。

## 11. 20 个 API 路由回归（只读 GET）

OpenAPI 实际暴露 **76 个路径 / 49 个 GET / 14 个 tag**。按 tag 抽样 17 个只读端点实打：

| 结果 | 端点 |
|---|---|
| 200 | `/`、`/api/health`、`/api/decks`、`/api/images/review/next`、`/api/path/status`、`/api/phonetics`、`/api/phrase/today`、`/api/practice/custom`、`/api/rhythm/today`、`/api/synonym/today`、`/api/translate/stats`、`/api/words/notes`、`/api/wt/skills`、`/api/zsb/phrases` |
| 200（补必填参数后） | `/api/sessions/pending?deck_key=zhuanshengben`、`/api/speech/audio?word=bank`、`/api/vocab/detail?word=bank` |
| 图片可访问性 | `/wordimg/32925.jpg` → 200；`/wordimg/33749_card.png` → 200 |

**未执行任何写操作（无 POST/PUT/DELETE）**，避免改动生产数据。

## 12. 新增功能测试结果（副本）

| 编号 | 测试 | 结果 |
|---|---|---|
| A | 原 11,809 个 `words.id` 全量不变 | **PASS** |
| B | 四组枚举映射 | **PASS** |
| C1–C3 | 词卡资产创建 + 子表隔离（无实拍行） | **PASS** |
| C4 | 同 `sha256` 重复资产被拒 | **PASS**（`UNIQUE constraint failed: assets.sha256`） |
| C5 | 同 `(task,sense,sha)` 重复入库被拒 | **PASS** |
| D | 词卡资产写入实拍元数据被拦 | **PASS**（`asset_type mismatch: not real_photo`） |
| E | 事务回滚后计数不变 | **PASS**（1 → 1） |
| F | 重开连接后 `quick_check` / FK / 计数 | **PASS**（ok / 0 / 1） |

> 首版测试脚本 E 项"回滚成功"是**假阳性**：`con.rollback()` 把前置 fixture 一起回滚了，导致后续 D 项在空表上运行。改用 `SAVEPOINT` 隔离后，D 项才暴露真实缺陷（跨类型元数据未被阻止），进而补了 3 个触发器。**这是本轮最重要的自我纠错**。

## 13. 原有功能兼容性

- **零破坏**：全部改动均为新建表/触发器/索引，`words` 的 22 列、4 个索引、所有既有表行数均未变。
- 老代码（`db.py` 的 `VocabDB`）不知道新表存在，照常运行；新表对旧查询完全不可见。
- 风险点：`foreign_keys=0`（库默认关闭）→ 新表的 FK 只在**显式开启**的连接上生效。08 写库服务必须在连接级执行 `PRAGMA foreign_keys=ON`，否则 FK 形同虚设。**这一点尚未在应用层落地（BLOCKED，需 4C′）**。

## 14. 数据备份与恢复证据

| 项 | 值 |
|---|---|
| 副本路径 | `migrations/_work/vocabflash.copy.db` |
| 副本大小 | 10,358,784 B（生产 10,350,592 B，差异为新表） |
| 创建方式 | `sqlite3.backup()` 官方 API |
| 可恢复性 | 副本 `quick_check=ok`、`foreign_key_check=[]`，可直接作为回滚目标 |
| 生产库 sha256 | `33818bc298e486ebd16943429eba46b68054269c18f05024af20f2bcc2b6a7c6` |

## 15. PASS / FAIL / BLOCKED

**PASS（12 项）**：结构核验、26/27 差异解释、副本创建、13 表 + 3 触发器迁移、id 全量不变、FK 0 违规、`quick_check` ok、370 项既有测试、17 端点 API 冒烟、图片全量盘点、枚举映射、幂等/隔离/回滚/重启测试。

**FAIL（0 项）**。

**BLOCKED（4 项，均需你决策或后续阶段授权）**：
1. **word_id 身份模型**（§3 选项 A/B）——未裁定前不能建 `assets` 关联策略。
2. **`_state/strategy_change_log.jsonl`**——协议 §5.4 要求 JSONL 文件，**本轮按"不得用数据库表替代协议规定的日志"未建**，待 4C′ 单独实现。
3. **08 受控写库服务**——尚未实现；当前任何 router 都能写库，收口属代码改动，本轮未授权动源码。
4. **10,246 张历史图片的资产化回填**——需先定 word_id 模型 + 授权写正式库。

## 16. 生产数据库未修改的证据

| 证据 | 值 |
|---|---|
| 迁移前 sig | `10350592 B / mtime 1793772230` |
| 迁移后 sig | `10350592 B / mtime 1793772230`（**完全一致**） |
| 测试前/后 sig | 同上 |
| sha256 | `33818bc298e486ebd16943429eba46b68054269c18f05024af20f2bcc2b6a7c6` |
| 访问方式 | 全程 `file:...?mode=ro` 或 `sqlite3.backup()` 源端只读 |
| 写入位置 | 仅 `migrations/_work/vocabflash.copy.db` |

**本轮未调用 Pixabay、未调用任何图像生成 API、未做词汇批处理、未在报告中出现任何 API Key。**

---

### 待你裁定（阻塞 4C′ 的两个问题）
1. **word_id 身份模型**：选项 A（按行，需改协议 §4ter）还是选项 B（按词形，推荐）？
2. **是否授权**：把 `assets` 关联层与 08 受控写库服务落到代码（需修改 `backend/app/`，本轮未动）。

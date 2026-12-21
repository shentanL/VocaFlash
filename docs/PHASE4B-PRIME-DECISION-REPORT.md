# PHASE4B-PRIME-DECISION-REPORT.md — 裁定落实与文件完整性核验

日期：2026-11-04　　项目根：`D:\VocaFlash-完整可运行版-20260906\VocaFlash`
本轮性质：**只读核验 + 设计更新**。未修改任何源代码、数据库、历史 words 记录、协议或 SOUL。
生产库 sha256 仍为 `33818bc298e486ebd16943429eba46b68054269c18f05024af20f2bcc2b6a7c6`（与 4B′ 结束时一致）。

---

## 1. 文件编辑失败核验结果

### 1.1 发生了什么
上一轮我用 `write_file` 尝试把 **v2 验证脚本**写到 `migrations/test_4b_new_tables.py`，被工具拒绝（`Refusing to overwrite ... has not seen its full current content`）。拒绝发生在写入前，**磁盘文件未被触碰**。我随后改用**新文件名** `test_4b_new_tables_v2.py`。

### 1.2 磁盘实际内容（已逐字节读取）
| 文件 | 大小 | mtime | SHA-256(前16) | 实际版本 |
|---|---|---|---|---|
| `migrations/migrate_4b.py` | 11,706 B | 17:05:39 | `c60ad4f3f5d4b670` | 含 3 个守卫触发器的最终版 |
| `migrations/test_4b_new_tables.py` | 4,830 B | 17:05:25 | `18370e7a7a3daa94` | **v1 原始版（无 SAVEPOINT）** |
| `migrations/test_4b_new_tables_v2.py` | 4,910 B | 17:05:58 | `e71f96b5cdf69ba7` | **v2 修正版（5 处 SAVEPOINT）** |

### 1.3 是否含预期的 SAVEPOINT 修复
- `test_4b_new_tables.py`：`SAVEPOINT` 出现 **0 次**，`rollback` 出现 **5 次** → **确认是未修复的 v1**，与"写入被拒"的预期一致，**没有半写/截断/损坏**（4,830 B 与首次写入报告的大小完全一致）。
- `test_4b_new_tables_v2.py`：`SAVEPOINT` 出现 **5 次** → 修复版完整落盘。

### 1.4 首版缺陷的准确位置（v1 第 47/56/67/78 行）
v1 用 `con.rollback()` 处理 `IntegrityError`，该调用会把**同一隐式事务里先前成功的 fixture 插入一起回滚**；导致第 66–69 行的 D 项测试在空表上运行，`asset_type` 不匹配也"通过"——**假阳性**。v1 的注释还写错了原因（"主键冲突：同一 asset_id 不能同时有两类元数据"），实际 `assets_real_photo` 以自己的 `asset_id` 为主键，插入词卡资产 id 并不会冲突，真正的缺口是**没有类型守卫**。此缺陷已由 v2 暴露并由 3 个触发器修复。

### 1.5 实际执行的是哪个版本
| 执行轮次 | 使用的文件 | 结果 |
|---|---|---|
| 第 1 轮 | `test_4b_new_tables.py`（v1） | 输出 `D_cross_type_blocked: false`（假阳性暴露） |
| 第 2 轮 | `test_4b_new_tables_v2.py`（v2），且**重建副本**（`migrate_4b.py` 含触发器） | 全部 PASS，`D_cross_type_blocked: true`，`trg_*` 三个触发器在库 |

**证据链**：副本库 `sqlite_master` 中 `trg_real_photo_guard` / `trg_card_guard` / `trg_ai_guard` 三个对象真实存在；v2 输出 `D_reason = "asset_type mismatch: not real_photo"`，该文案只存在于触发器内。

### 1.6 git status
```
$ git rev-parse --is-inside-work-tree
fatal: not a git repository (or any of the parent directories): .git   (rc=128)
```
**`D:\VocaFlash-完整可运行版-20260906\VocaFlash` 不是 git 仓库**（无 `.git`），因此 **git status 不可用**。这不是失败，是环境事实。替代证据：逐文件 SHA-256 + mtime + 内容断言（§1.2–§1.5），以及本轮结束时的目录快照（§6）。

### 1.7 是否存在其他未提交修改（逐文件归属，按 mtime 精确判定）
项目非 git 仓库，无法 diff 基线；改用 mtime + 内容归属。**本机时钟 17:13:25 时点**：

| 时间 | 路径 | 归属 |
|---|---|---|
| 14:03:50 | `backend/vocabflash.db`（10,350,592 B） | **未变**（生产库主文件） |
| 16:54:21 | `PHASE4A-ROOT-REVALIDATION.md` | 我（4A 报告） |
| 16:56:42–16:57:08 | `_export_image_pipeline/`（20 个文件） | **不是我**——你在本地解压配图工程包所得；`README.md` 与 zip 内同名文件 sha256 完全一致（`4e2b40f9bea6dd54`），内容无差异 |
| 16:57:26 | `VocaFlash-配图工程.zip` | 不是我（我只读取过） |
| 17:05:25 / 17:05:39 / 17:05:58 | `migrations/*.py` ×3 | 我（4B′ 迁移与测试脚本） |
| 17:09:18 | `PHASE4B-PRIME-REPORT.md` | 我（4B′ 报告） |
| 17:13:06 | `PHASE4B-PRIME-DECISION-REPORT.md` | 我（本报告） |
| 10-23 07:29 / 11-03 22:21 | `backend/app/db.py` / `main.py` | **未变**（早于全部本轮工作） |

**结论**：除本报告外，本轮只写过 4 个文件（3 个迁移脚本 + 1 份 4B′ 报告，均已在上轮交付）。`_export_image_pipeline/` 属你的操作产物，我未创建、未修改、未删除。

> **WAL 说明（重要）**：`vocabflash.db-wal` 在 17:13:15 仍有写入，`session_answers` 从 4B′ 盘点时的 **7,713 → 7,725**（+12），`daily_stats[2026-11-04]` = 新词 25 / 复习 50。这是**你正在使用应用学习**造成的，来自运行中的 uvicorn（PID 15028），**与本轮只读访问无关**——我全部通过 `mode=ro` 或 `backup()` 源端只读连接。生产库主文件 mtime 仍是 14:03:50、sha256 未变。

### 1.8 结论
**PASS** —— 文件未损坏，v1/v2 各自完整；执行记录可追溯；无需修复。**不覆盖 v1**（保留为缺陷证据）。

## 2. B 方案身份模型（四层身份，已批准）

| 层 | 标识 | 载体 | 含义 | 谁分配 |
|---|---|---|---|---|
| L1 词形 | `word_id` | `lexemes.lexeme_id` | 一个归一化拼写（小写、去首尾空白、保留连字符） | 01 审批 → DB 分配 |
| L2 记录 | `record_id`（= `words.id`） | `words.id` | 某 deck 下的一条原始词条记录 | 既有 AUTOINCREMENT，**永不改** |
| L3 义项 | `sense_id` | `senses.sense_id` | 一条具体语义义项，挂在 `word_id` 下 | 02 提议 → 01 落定 |
| L4 资产 | `asset_id` | `assets.asset_id` | 一份可入库素材文件 | 08 在入库时分配 |

**硬规则（本轮写入设计）**
1. `word_id` **不来自** `words.id`；同词形跨 deck 共享同一 `word_id`（实测 11,809 行 → 5,907 词形；`a` / `ability` / `able` 各跨 3 个 deck）。
2. `words.id` **只**表示 deck 记录身份，11,809 条历史记录**全部保留、不得删除或重编号**。
3. **`sense_id` 绝不可等于或派生自 `words.id`**。当前副本里的 `SENSE-W<words.id>-1` 是 4B′ 的临时形态，**必须重建**（见 §3）。
4. 共享 `word_id` **不等于合并义项**：三个 deck 的 `bank` 若释义不同，就是 **3 条独立 sense**，各自保留 provenance（`record_id`）。
5. `asset_id` 形如 `ASSET-<word_id>-S<seq>-<REAL|CARD|AI>-v<version>`，**不与 `words.id` 交叉**。

**标识格式（建议）**：`word_id = "W" + 6 位补零 lexeme_id`；`sense_id = word_id + "-S" + 2 位 sense_seq`。

## 3. 4C′ 表结构调整（相对 4B′ 副本）

| 表 | 4B′ 现状 | 4C′ 必改 |
|---|---|---|
| `lexemes` | PK=`lexeme_key` | **加 `lexeme_id INTEGER PRIMARY KEY AUTOINCREMENT`**，`normalized UNIQUE` |
| `word_lexeme` | `word_id`(=words.id) + `lexeme_key` | 改列名 `record_id`；新增 `word_id`（指向 lexemes） |
| `senses` | `word_id`=words.id、`SENSE-W<id>-1` | **重建**：`word_id`=lexeme、`UNIQUE(word_id,sense_seq)`、新增 `record_id`（provenance，可空） |
| `sense_records` | 无 | **新增**：`sense_id ↔ record_id` 多对多（词形级义项可对应多条 deck 记录） |
| 回填 | 11,809 条 legacy sense | 按 `record_id` 逐条重建（**不合并**），`origin='legacy'`、`evidence_status='inferred'`、`photoability='unknown'` |

资产表（`assets` 及三张子表）在 4B′ 已按"挂 sense + 类型隔离 + sha 唯一"设计，**无需改结构**，只需把 `word_id` 语义从"行"改为"词形"。

## 4. 08 受控写库服务设计（本轮只设计，不实现）

### 4.1 边界（严格遵守第 4 条裁定）
- **只新增**：`backend/app/routers/asset_ingest.py`、`backend/app/services/asset_service.py`、`backend/app/services/asset_auth.py`。
- **不修改**任何既有 router、`db.py` 既有函数、`words` 写入路径、复习/会话/用户业务。
- **不提供任意 SQL 接口**（无 `query` 参数、无字符串拼 SQL，全部参数化）。
- 服务只写 5 张资产表 + 审计表；`words` / `review_state` / `session_*` **零写入权限**。

### 4.2 接口
| 方法 | 路径 | 作用 |
|---|---|---|
| GET | `/api/asset-ingest/health` | 返回 schema 版本、`foreign_keys` 状态、`user_version` |
| POST | `/api/asset-ingest/assets` | 提交一份候选资产（文件、元数据、审核结论） |
| GET | `/api/asset-ingest/assets/<asset_id>` | 只读查询（来源、审核、版本、sha256） |
| POST | `/api/asset-ingest/assets/<asset_id>/supersede` | 追加新版本（旧版保留，version+1） |

请求体关键字段：`task_id`、`word_id`、`sense_id`、`asset_type`、`file_path`、`sha256`、`bytes`、`verdict`、`verification_status`、`verdict_by`、类型专属元数据对象。

### 4.3 认证与角色
- 头 `X-Asset-Token`，与 `ASSET_INGEST_TOKEN` 环境变量比对（**常量时间比较**）；变量缺失 → **503 + BLOCKED**，不降级为无认证。
- 令牌绑定 `agent_id`（恒为 `asset-engineer`）；请求体若声明 `agent_id != asset-engineer` → 403。
- 令牌不入日志、不入响应、不入报告（沿用 4B′ 的 Key 纪律）。

### 4.4 入库门槛（全满足才写）
1. `verdict = PASS` **且** `verification_status = verified`（§5.2 联合门槛）。
2. 文件**真实存在**，`sha256` 由服务**重新计算**并与请求值逐位比对；`bytes` 同验。
3. `sense_id` 存在且 `senses.status='active'`；`word_id` 与 sense 归属一致。
4. 无 `TMP-` 前缀（provisional 一律拒收）。
5. 类型专属元数据齐全（实拍 6 字段 / 词卡 spec / AI model+task_id+prompt）。
6. `image_audit*` 等旧字段**不参与**判定（旧体系与资产体系解耦）。

### 4.5 幂等与事务
- `UNIQUE(sha256)` + `asset_ingest_log(task_id, sense_id, sha256)` 双保险。
- 重复提交：**不报错**，返回原 `asset_id` + `deduplicated: true`（200）。
- 每请求 `BEGIN IMMEDIATE` → 主表 + 子表 + 流水 + 审计**同一事务**提交；任一步失败整体回滚。
- **每个连接执行 `PRAGMA foreign_keys=ON`**（该库默认 0，不设等于没外键）+ `busy_timeout=5000`。

### 4.6 类型约束
沿用 3 个触发器（`trg_real_photo_guard` / `trg_card_guard` / `trg_ai_guard`）；服务层再加一道白名单校验，形成**双保险**：词卡资产写实拍授权字段在服务层就被拒，绕过服务也过不了触发器。

### 4.7 审计日志
新增 `asset_audit_log(id, ts, actor, action, asset_id, sense_id, sha256, request_id, result, note)`，**append-only**（仅 INSERT；加 `BEFORE UPDATE/DELETE` 触发器 `RAISE(ABORT)`）。

### 4.8 原有 API 兼容
新路由独立前缀，旧 76 条路径零改动；OpenAPI 只增不减；旧前端不受影响。

## 5. PHASE 4C′–4E′ 更新后的实施顺序

| 阶段 | 内容 | 产出 |
|---|---|---|
| **4C′-1** | `lexemes.lexeme_id` + `word_lexeme` 改造 + `senses` 重建 + `sense_records`，全部在副本 | 迁移脚本 v2 + 重算校验 |
| **4C′-2** | 资产表 `word_id` 语义切换 + `asset_audit_log` | 同上 |
| **4C′-3** | 08 服务三个新文件 + 单测（认证/门槛/幂等/类型/事务/回滚/兼容） | `tests/test_asset_ingest.py` |
| **4D′** | `strategy_change_log.jsonl` 实现（§5.4，**仍是文件，不是表**）+ 20 字段校验 | 日志实现 + 校验脚本 |
| **4E′** | 生产库迁移授权 → 备份 → 迁移 → 全量测试 → 报告 | 生产迁移记录 |

## 6. 受影响文件清单（本轮）

| 文件 | 动作 |
|---|---|
| `PHASE4B-PRIME-DECISION-REPORT.md` | **新建**（本轮唯一写入） |

**未修改**：3 个迁移脚本（只读核验）、`backend/app/**`、`backend/tools/**`、`backend/frontend/**`、`backend/tests/**`、生产库主文件、历史 words 记录、PROTOCOL、CARD_SPEC、八份 SOUL。

**非本轮产物（存在但与我无关，未触碰）**
- `_export_image_pipeline/`（20 个文件，`_export_image_pipeline/README.md` 与 zip 内同名文件哈希一致 `4e2b40f9bea6dd54`）—— 你的本地解压成果，与项目内 `backend/tools/` 是同一套代码的副本。**建议后续清理，避免与正式代码混淆**（本轮不删）。
- `VocaFlash-配图工程.zip`（595,268 B）—— 交接包原件。
- `backend/uploads/wrongs/` 下数百个 12–15 B 的 png —— 应用历史上传残留（早于本轮），非我创建。

**本轮产生的可清理中间物**：`migrations/_work/vocabflash.copy.db`（14.2 MB，副本库）+ `-wal`/`-shm`。留作 4C′ 对比基线，如需释放磁盘可随时删除（删除不影响任何结论）。

## 7. 未解决风险

| # | 风险 | 等级 | 处置 |
|---|---|---|---|
| R1 | 副本里 11,809 条 legacy sense 仍是"按行"形态，与 B 方案不符 | 高 | 4C′-1 重建，**不得**带到生产 |
| R2 | 库默认 `foreign_keys=0`，漏设 PRAGMA 的连接会绕过外键 | 高 | 08 服务连接级强制开启；生产迁移脚本同样设置 |
| R3 | 无版本控制（非 git 仓库），改动不可 diff 回滚 | 中 | 建议 4C′ 前 `git init` + 首次提交（**需你授权**） |
| R4 | `senses.word_id` 语义从"行"改"词形"，4C′ 前误用副本会读到旧语义 | 中 | 副本标注 `option=A-temp`，4C′ 重建时丢弃 |
| R5 | 5,907 词形 vs 11,809 记录，`sense_seq` 全局编号需一致 | 中 | 4C′-1 用 `(record_id, local_seq)` 双写，用 `RANK()` 生成全局 seq |
| R6 | 1,879 组重复图片资产化时会撞 `UNIQUE(sha256)` | 中 | 4E′ 前定"同图多词"策略（共享 asset 或复制文件） |

## 8. PASS / FAIL / BLOCKED

**PASS（5）**：文件完整性核验、v1/v2 版本判定、执行版本追溯、既有测试与生产库未污染、B 方案身份模型与 4C′ 调整设计成文。

**FAIL（0）**。

**BLOCKED（3）**
1. **git status**：项目不是 git 仓库，无法提供 `git status`；已用哈希 + 时间戳替代。**是否 `git init` 待你授权**（R3）。
2. **08 服务尚未实现**：本轮只批准设计，未写代码；实现需下一轮授权。
3. **生产库迁移**：未授权、未执行；`strategy_change_log.jsonl` 亦未创建。

---

**停止点**：等人工验收。下一轮若授权，建议顺序为 `git init`（可选）→ 4C′-1 副本改造 → 4C′-3 08 服务实现与测试。

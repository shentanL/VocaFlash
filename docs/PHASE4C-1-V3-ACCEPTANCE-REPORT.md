# PHASE4C-1-V3-ACCEPTANCE-REPORT.md — V3 设计与独立审查验收

日期：2026-11-04　　项目根：`D:\VocaFlash-完整可运行版-20260906\VocaFlash`
**本轮未执行迁移、未改生产库、未改 4B′ 副本、未改 `backend/app/`、未调 Pixabay/生图、未回填资产。**

| 指纹 | 值 |
|---|---|
| 生产库 `backend/vocabflash.db` | `33818bc298e486ebd16943429eba46b68054269c18f05024af20f2bcc2b6a7c6`（mtime 14:03:50，未变） |
| 4B′ 副本 `migrations/_work/vocabflash.copy.db` | `bdb51bef0de890cba861ed7cbf3587df08193c545dc1b34ed2259e869dec48a2`（未变） |
| Git | `8bdb8ea` → 本轮新增 commit（见 §7） |

---

## 1. 交付物清单（全部真实存在）

| 文件 | 大小 | 状态 |
|---|---|---|
| `PHASE4C-1-MIGRATION-DESIGN-V3.md` | 38332 B | V3.3（两轮审查后修订） |
| `PHASE4C-1-V3-CHANGELOG.md` | 7986 B | V2→V3→V3.2 变更史 |
| `docs/reviews/4c1-v3/out-0{2,6,8}.txt` | 3 份 | 第一轮审查原文 |
| `docs/reviews/4c1-v3b/out-0{2,6,8}.txt` | 3 份 | 第二轮 delta 审查原文 |
| `migrations/fk_rename_lab_v2.py` + `_work/fklab_v2/result.json` | — | 新增 6 组 SQLite 实验 |
| `_work/staging_dryrun_v3.json`、`_work/pos_audit_v3.json` | — | 算法与 POS 证据 |

## 2. 审查结论（两轮，真实 profile 调用）

**第一轮**（审 V3.1）：**02 FAIL / 06 FAIL / 08 FAIL**。共 20+ 条问题，其中 8 条属高危（事务内 FK no-op、判定置于 COMMIT 后、同名表冲突、值级 remap 缺失、两个唯一键自相矛盾、PASS 门禁可绕过、幂等不同维、幽灵资产直搬会悬挂）。

**第二轮**（审 V3.2，仅审"上轮问题是否闭合"）：

| Agent | 结论 | CLOSED | PARTIAL | OPEN |
|---|---|---|---|---|
| 02 | ACCEPT_WITH_CONDITIONS | 4 | 1（POS 定义） | 0 |
| 06 | ACCEPT_WITH_CONDITIONS | 6 | 2 | 1（legacy_id_map/meta 列） |
| 08 | ACCEPT_WITH_CONDITIONS | 5 | 2 | 1（id_registry） |

**V3 当前状态：NOT ACCEPTED。** 理由：三份均为"有条件接受"，且条件中有 3 项需要人工裁定，我不能自行关闭。按你设定的规则（任一关键审查 FAIL 不得标记 ACCEPTED），V3.1 直接不合格；V3.2/V3.3 属修复后待第三轮确认。

## 3. 我采纳并已闭合的（V3.3）

| # | 问题 | 修复 |
|---|---|---|
| 1 | 事务内 `PRAGMA foreign_keys=OFF` 是 no-op | 移到 BEGIN 之前；2×2 实验实证 |
| 2 | 判定在 COMMIT 后 → 无法回滚 | 全部检查移入事务内 |
| 3 | 名称冲突只解 3 张 | 枚举 9 张待改名表；建表只做一次（V3.2 重复建 assets） |
| 4 | `legacy_id_map`/`migration_meta` 无 DDL | §4.2 给全 DDL + 旧表 ALTER 说明 |
| 5 | 值级 remap 缺失 | 步骤 9 + `legacy_id_map` 载体 |
| 6 | 两个资产唯一键自相矛盾 | 统一 `UNIQUE(sense_id, asset_type, version)` |
| 7 | PASS 门禁可被 NULL/UPDATE 绕过 | `IS NOT` + BEFORE UPDATE 防降级 + `verdict_by` 非空 |
| 8 | 审核流被门禁堵死 | 新增 `asset_candidates` |
| 9 | log 与 assets 幂等不同维 | 同维键 + `result` 列 + 同事务；被拒记录可落日志（CHECK 允许 rejected） |
| 10 | `assets.word_id` 可错配、`source_type` 可背离 | 两列均删除 |
| 11 | `asset_file` 单路径、缺 `file_format` | 拆 `asset_file_path`（canonical 唯一索引、`source_record_id` FK）+ 格式 CHECK |
| 12 | 触发器体/索引/序列副作用 | §3.2 三项实测 + §4 处置 |
| 13 | 判定归因错误（06 称 legacy 单因子） | 2×2 实测：**fk=OFF ∧ legacy=ON 的组合**才悬挂；已修正 06 的结论 |
| 14 | E5 只是 Python raise | 新增真 SIGKILL 实验（数据库自动回滚） |
| 15 | 备份未实测 | 实测 `integrity_check=ok` |
| 16 | 26 张旧表无名单 | 附录 A 列全 |
| 17 | POS 数字不可复现 | 定义写死（复合展开 + ALIAS）；**三度勘误为 11,679 / 4,448 / 无标签 8** |
| 18 | 变体缺"一变体一 canonical" | 加 `UNIQUE(variant_lexeme_id)` |

## 4. 仍未闭合（需你裁定，我不自行决定）

| # | 事项 | 阻塞点 |
|---|---|---|
| B1 | **`id_registry` 语义** | 协议 §4ter 要求"登记状态"，V3 以 DB 三表为身份源。选项：(a) 认定等价 + `lexemes.registry_status` 列；(b) 保留 JSON 仅作 01 审批记录 |
| B2 | **幽灵资产** `ASSET-W32925-01-CARD` | 方案 A 隔离表+删除 / 方案 B 保留+remap+标不可核验；均需书面授权，否则迁移不得提交 |
| B3 | **停机窗口** | 生产 WAL 8.3 MB 且应用在线；不停写则备份→BEGIN 窗口的写入会丢失 |
| B4 | 4,448 条多 POS 是否拆 sense | 建议不拆（语义判断属 02），结构已留 `pos_tags` |
| B5 | `assets_full` 视图 | 08 建议建 |
| B6 | 变体环检测触发器 | 02 建议补，V3.3 只加唯一约束 |

## 5. 证据（可复算）

- **staging**：Layer1 11,809 / Layer2 5,907 / 冲突 0；输入逆序 checksum 相同 `c80e8a16…a650f7`；`word_lexeme_checksum` `3d91492b…d3d`。
- **SQLite 实验**（3.53.1 / Py 3.11.15）：2×2 四行、触发器体改写、索引名冲突、`sqlite_sequence` 跟随、`DROP TABLE` 后 RENAME 报 `error in trigger …`、值级悬挂、正确顺序 FK 指向 `senses`、SIGKILL 回滚、备份 `integrity_check=ok`。
- **POS**：leading 11,679（98.9%）/ 多 POS 4,448（37.67%）/ 无标签 8 / 分布 0:8·1:7353·2:3366·3:861·4:188·5:31·6:2。

## 6. 本轮操作范围（自审）

| 类别 | 实际动作 |
|---|---|
| 读取 | V2/V3 设计、副本库（`mode=ro`）、fklab 结果、POS/staging JSON |
| 写入 | 仅 3 个设计/验收文档 + 1 个实验脚本 `fk_rename_lab_v2.py` + 审查原文拷贝到 `docs/reviews/` |
| 未做 | 迁移、建表、改生产库/副本、改 `backend/app/`、调外部 API、清理幽灵资产、回填资产 |

## 7. Git

本轮新增提交（文件级）：`PHASE4C-1-MIGRATION-DESIGN-V3.md`、`PHASE4C-1-V3-CHANGELOG.md`、`PHASE4C-1-V3-ACCEPTANCE-REPORT.md`、`migrations/fk_rename_lab_v2.py`、`docs/reviews/4c1-v3*/`。
未 reset、未 force push、未连远程、未删已跟踪文件；`backend/app/data/translate_sentences.full-913.bak.json` 按指示保留现状。

## 8. 建议的下一步

1. 你裁定 B1–B3（其余可选）。
2. 我按裁定出 V3.4（预计仅动 §7、§10、`lexemes.registry_status`）。
3. 第三轮 delta 复审（只审 V3.3 新增的 18 项修复 + 你的裁定落文），通过后再谈副本迁移。

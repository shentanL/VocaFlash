# PHASE4C-1-V3.4-CHANGELOG.md — V3.3 → V3.4 变更记录

日期：2026-11-04　　项目根：`D:\VocaFlash-完整可运行版-20260906\VocaFlash`
基线：V3.3（`PHASE4C-1-MIGRATION-DESIGN-V3.md`，commit `3313874`）
Git：本轮不 reset、不 force push、不连远程、不删已跟踪文件。

---

## A. 六项人工裁定的落文位置

| 裁定 | 落文 | 关键可执行物 |
|---|---|---|
| B1 SQLite 唯一身份源 | V3.4 §1、§1.1、§1.2 | `lexemes.registry_status`、`registry_ctx`、`id_registry_events`、3 个触发器 |
| B2 幽灵资产方案 B | V3.4 §4 | `asset_quarantine` + `quarantine_status='UNVERIFIABLE'` + 处置 6 条 |
| B3 生产迁移停写 | V3.4 §5 | 副本阶段 / 生产 8 条前置（含"无法确认写入者全停即中止"） |
| B4 多 POS 不拆 | V3.4 §6（沿用 V3.3 §5） | `definition_full` 逐字 + `pos_tags` 展开 + `parse_status` |
| B5 只读视图 | V3.4 §3.1 | `assets_full` 视图 + 实测不可写 |
| B6 环检测 | V3.4 §3.2 | INSERT/UPDATE 双触发器 + 同语言 + 唯一 variant |

## B. 新增机制与实测结果（`migrations/identity_lab_v34.py` → `_work/v34lab/result.json`）

| 测试 | 结果 |
|---|---|
| 无 01 上下文提升 `registry_status` | **REJECTED**（`registry change requires 01 context`） |
| 有上下文提升 | 自动产生 1 条事件：`provisional→registered`，actor=`orchestrator`，task_id 正确 |
| 改 / 删审计事件 | **双向 REJECTED**（append-only 触发器） |
| `provisional` 词形入库正式资产 | **REJECTED**（`lexeme not registered or sense not active`） |
| 隔离行状态写 `VERIFIED` | **REJECTED**（CHECK 只允许 `UNVERIFIABLE`） |
| 隔离行写入 + 不在 assets | 写入成功；assets 中 0 行 |
| `assets_full` 视图 | 返回 word_id=1/3 与 senses 一致；`INSERT INTO assets_full` → **REJECTED（view 只读）** |
| 变体 A→B、B→C | ALLOWED（链式合法） |
| 变体 C→A（成环）、UPDATE 造环、自关联、跨语言 | **全部 REJECTED** |
| UPDATE 合法改挂 | ALLOWED（无误杀） |

## C. 相对 V3.3 的具体改动

1. `lexemes` 增 `registry_status` / `registered_at`；历史词形迁移时直接 `registered`，并生成 5,907 条 `register` 事件。
2. 新增 `registry_ctx`（单行上下文）与 `id_registry_events`（append-only）。
3. 新增 `trg_reg_ctx_required` / `trg_reg_event` / `trg_events_append_only_{upd,del}`。
4. 新增 `trg_assets_require_registered`：资产必须挂 `registered` 词形下的 `active` sense。
5. 新增 `assets_full` 视图（不向 assets 加冗余列）。
6. `lexeme_variants` 增 INSERT/UPDATE 环检测触发器；明确"允许链式、禁止成环"。
7. 新增 `asset_quarantine`（B2 十三字段）与处置流程；明确**不写 `asset_file`**、不进 `assets`、不参与展示与统计。
8. §7 事务顺序新增步骤：写注册事件、写隔离行、移出 assets/log 的顺序约束。
9. §8 验收新增 V20–V26 七项。

## D. 明确保留（未因新增裁定删改）

双层 staging（11,809 / 5,907，checksum `c80e8a16…a650f7`）｜SQLite 2×2 因子实验结论｜触发器 DDL 保存与重建规则｜9 张同名表处理 ｜全部子表 FK 目标断言｜`asset_candidates` 候选体系｜`asset_file` + `asset_file_path` 内容去重｜NULL 安全 PASS+verified 门禁 + 防降级｜值级 sense_id remap｜POS 复合展开口径（11,679 / 4,448 / 8）｜26 张旧业务表逐表哈希｜SIGKILL 回滚实验｜备份 `integrity_check` 实验。

## E. 本轮未做（禁令）

未迁移、未改生产库、未改 4B′ 副本、未改 `backend/app/`、未建 08 服务、未调 Pixabay / 生图、未回填资产、未删图片、未清理幽灵资产、未停生产应用、未连远程。
`_state/id_registry.json`：项目内不存在（`ls` 未命中）；未创建、未删除。

## F. 新增证据文件

| 文件 | 内容 |
|---|---|
| `migrations/identity_lab_v34.py` | B1/B2/B5/B6 机制实验（6 组、17 个断言） |
| `migrations/_work/v34lab/result.json` | 实测输出 |
| `docs/reviews/4c1-v3c/out-0{2,6,8}.txt` | 第三轮独立审查原文 |

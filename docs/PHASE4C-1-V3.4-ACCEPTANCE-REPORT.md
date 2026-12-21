# PHASE4C-1-V3.4-ACCEPTANCE-REPORT.md — V3.4 裁定落实与第三轮审查验收

日期：2026-11-04　　项目根：`D:\VocaFlash-完整可运行版-20260906\VocaFlash`
**本轮未迁移、未改生产库、未改 4B′ 副本、未改 `backend/app/`、未停生产应用、未清理幽灵资产。**

| 指纹 | 值 |
|---|---|
| 生产库 | `33818bc298e486eb…`（未变） |
| 4B′ 副本 | `bdb51bef0de890cb…`（未变） |
| `_state/id_registry.json` | **项目内不存在**（全库 0 命中），未创建、未删除 |

---

## 1. 六项裁定的落实情况

| 裁定 | 状态 | 证据 |
|---|---|---|
| B1 SQLite 唯一身份源 + `registry_status` + `id_registry_events` | **已落实（V3.4.1 强化）** | `registry_approvals` 一次性消费 + 事件 append-only，17 项实测 |
| B2 幽灵资产方案 B（隔离 + `UNVERIFIABLE`） | **已设计，未执行** | `asset_quarantine` 13 字段 + 删除顺序实测；实际清理属禁令 |
| B3 生产迁移停写 | **已设计，未演练** | §5 八条前置；本轮不停机 |
| B4 多 POS 不拆 | **已落实** | `definition_full` 逐字 + `pos_tags` 展开；11,679 / 4,448 / 8 |
| B5 只读视图 `assets_full` | **已落实** | 视图不可写实测；`word_id` 与 senses 全等 |
| B6 变体环检测 | **已落实** | INSERT/UPDATE 双触发器 + 同语言 + 自关联；链式合法 |

## 2. 第三轮独立审查（真实 profile 调用）

| Agent | overall | FAIL 项 | 关键发现 |
|---|---|---|---|
| 02 | ACCEPT_WITH_CONDITIONS | 4 | `registry_ctx` 是**永续全局开关**（改一行就永久获得 01 身份）；历史 5,907 词形直接 `registered` 属"追认"；变体跨语言只测了 INSERT；`legacy_id_map` 唯一键行为未写清 |
| 06 | ACCEPT_WITH_CONDITIONS（**按字面执行则 REJECT**） | 5 | 复刻 §7 时**步骤 4 立即失败**（`migration_meta already exists`）；`assets_full` 建于改名之前会冲突；步骤 9 删除顺序在 FK ON 下失败；隔离 sha 可被重放；停写清单缺 WAL 句柄/备份方式；**`backend/app` 全库 0 处设置 `PRAGMA foreign_keys=ON`** |
| 08 | ACCEPT_WITH_CONDITIONS（**不可按字面执行 4C-1**） | 3 | 资产可改 `sense_id` 绕过注册门槛；隔离后删日志导致审计链断且可重放；候选与隔离两类关系未定义；分型门槛缺失 |

**结论：三份均为"有条件接受"，无一份 ACCEPT → V3.4 不满足 ACCEPTED 条件。**

## 3. V3.4.1 已闭合的（第三轮当场可修项）

| # | 问题 | 修复 | 实测 |
|---|---|---|---|
| 1 | `registry_ctx` 全局开关 | `registry_approvals`（按词形 + 目标状态 + 一次性消费 + actor 绑定） | 无审批 REJECTED；有审批通过并消费；二次使用 REJECTED |
| 2 | 历史登记"追认" | 批量写 5,907 条审批再 UPDATE → 5,907 条事件，可追溯到 `4C1-MIGRATION` | 设计层面闭合 |
| 3 | 资产可改 `sense_id`/`sha`/`version` | `trg_assets_retarget_guard` | 三项全部 REJECTED |
| 4 | 隔离 sha 可重放 | `trg_asset_file_no_quarantined_sha` + 日志 `result='quarantined'` 保留 | 再入库 REJECTED；同键重放 UNIQUE 失败 |
| 5 | 变体跨语言只测 INSERT | `trg_variant_lang_upd` | UPDATE 跨语言 REJECTED |
| 6 | canonical 未定义 | 沿 variant→canonical 上溯至无出边，链深上限 32 | 规则成文 |
| 7 | 13 张同名对象 | §7 改名清单补 `migration_meta/legacy_enum_map/task_state/batch_reports` | 设计层面闭合 |
| 8 | 视图创建顺序 | `DROP VIEW IF EXISTS` → 改名完成 → 建视图 | 设计层面闭合 |
| 9 | 幽灵资产删除顺序 | `assets_card` → `asset_ingest_log` → `assets`（实测先删父表必失败） | FK 实验证实 |

## 4. 仍未闭合（需你裁定或需下一轮工作）

| # | 事项 | 类型 |
|---|---|---|
| O1 | **DB 无法证明"谁"是 01**：`actor` 仍自报，真认证必须在 08 服务层（本轮禁改 `backend/app/`） | 架构级，需服务层授权 |
| O2 | **`backend/app` 全库 0 处 `PRAGMA foreign_keys=ON`** —— 不修则所有 FK 形同虚设 | 代码改动，需授权 |
| O3 | 停机清单补充项：`-wal`/`-shm` 句柄、Windows rename 不对称、备份必须 `backup()` 而非 `cp`、迁移后验证应用连接 FK=ON | 需在副本演练中验证 |
| O4 | 迁移耗时 / 回滚耗时 / 全量迁移演练 | **未执行**（禁令） |
| O5 | 幽灵资产实际迁移 | **未执行**（禁令） |
| O6 | 协议 §4ter 尚未同步 SQLite 为权威源 | 协议改动，需单独授权 |
| O7 | 第四轮 delta 复审未做 | 按规则不得跳级 ACCEPTED |

## 5. 本轮新增证据

| 文件 | 内容 |
|---|---|
| `migrations/identity_lab_v34.py` → `_work/v34lab/result.json` | B1/B2/B5/B6 机制 17 项断言 |
| `migrations/identity_lab_v341.py` → `_work/v34lab/result_v341.json` | V3.4.1 补丁 12 项断言（审批消费、身份列不可改、隔离 sha、跨语言 UPDATE） |
| `docs/reviews/4c1-v3c/out-0{2,6,8}.txt` | 第三轮审查原文 |
| `PHASE4C-1-MIGRATION-DESIGN-V3.4.md` | 设计（含 §8.5 V3.4.1 修订） |
| `PHASE4C-1-V3.4-CHANGELOG.md` | 变更记录 |

## 6. 状态判定

| 项 | 判定 |
|---|---|
| 人工裁定已落实 | B1/B4/B5/B6 **已落实**；B2/B3 **设计完成，未执行** |
| 设计已完成 | 是（V3.4 + V3.4.1） |
| 独立审查已接受 | **否** —— 三份均为 ACCEPT_WITH_CONDITIONS，条件未全部闭合 |
| 需要后续副本测试 | 全量迁移、停机演练、耗时/回滚 |
| 尚未实施 | 迁移、幽灵资产清理、服务层认证、协议修订 |

**最终状态：NOT ACCEPTED。** 按规则，第二轮/第三轮的 ACCEPT_WITH_CONDITIONS 不能自动转为 ACCEPTED；需第四轮 delta 复审确认 V3.4.1 修复，且 O1–O3 得到你的裁定或授权。

## 7. Git 与边界

- 本轮新增：V3.4 设计、CHANGELOG、本报告、`identity_lab_v34.py`、`identity_lab_v341.py`、`docs/reviews/4c1-v3c/`。
- 未 reset、未 force push、未连远程、未删已跟踪文件。
- 未迁移、未改库、未改 `backend/app/`、未调 Pixabay/生图、未回填、未删图、未停应用。

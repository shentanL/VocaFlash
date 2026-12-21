# PHASE4A-ROOT-REVALIDATION.md — 正式项目根更正后的环境盘点与设计适配性审查

日期：2026-11-04　　性质：**纯只读**。本轮未创建/修改任何源代码、数据库、业务数据、协议或 SOUL。
正式项目根：`D:\VocaFlash-完整可运行版-20260906\VocaFlash`（旧路径 `D:\VocabLab` 自此仅作为"协议与历史设计存放处"，不再视为项目根）。
证据标注：**VERIFIED**（实际文件/DB/环境）｜**INFERRED**｜**UNKNOWN**。

---

## 1. 正式项目目录确认（VERIFIED）

| 检查 | 结果 |
|---|---|
| 根目录存在 | ✅ 含 `start.bat` / `stop.bat` / `backend` / `docs` / `scripts` / `research` / README 等 |
| `PROTOCOL.md`、`CARD_SPEC.md` 是否在根内 | ❌ **均不存在** |
| `_state/`、`01-analysis/` 是否在根内 | ❌ **均不存在** |
| 是否已有 `PHASE4A-ROOT-REVALIDATION.md` | ❌ 本文件为首次创建 |

**结论**：协议基线（V1.5.5 / CARD_SPEC V1.1.1）与其归档、以及此前 10 份设计/报告，**全部位于旧目录 `D:\VocabLab`**，不在新项目根内。**未复制、未新建**（按任务要求只定位并报告）。

## 2. 实际技术架构（VERIFIED）

```
VocaFlash/
├─ start.bat / stop.bat / start_hidden.vbs      ← 启动器（杀占 8300 → 拉 uvicorn → 开浏览器）
├─ backend/
│   ├─ .venv/  (Python 3.11.15, uv 创建)
│   ├─ requirements.txt  fastapi, uvicorn, edge-tts, librosa, numpy,
│   │                    soundfile, python-multipart, httpx, pytest,
│   │                    rapidocr, onnxruntime, fsrs
│   ├─ .env  ← 已配置 5 个密钥（键名见 §6）
│   ├─ vocabflash.db  (SQLite, WAL, 10.35 MB, integrity_check=ok)
│   ├─ app/  (FastAPI)
│   │   ├─ main.py (162 行, 20 个 include_router)
│   │   ├─ db.py   (2014 行, 26 张表 DDL + 单连接 + threading.Lock)
│   │   ├─ vocab.py / vocab_features.py
│   │   ├─ core/   33 个模块（ai_tutor, ocr, countdown, level, palace, sm2…）
│   │   ├─ routers/ 20 个（ai, decks, exams, image_review, palace, path,
│   │   │            phonetics, phrases, practice, speech, stats, study,
│   │   │            tutorials, vocab_features, words, wrongs, wt,
│   │   │            synonyms, translate, cartoon）
│   │   └─ data/   66 个 JSON（题库、辨形、作文、教程…）
│   ├─ frontend/  11 个 HTML + assets/（含 study.js / path.js / vocab.js…）
│   ├─ static/wordimg/  10,399 张配图
│   ├─ tools/     10 个配图流水线脚本
│   └─ tests/     29 个 pytest 文件
└─ scripts/ 156+16 个运维/内容脚本
```

**关键判断**：这不是"待建项目"，而是一套**已上线运行、带完整前端 + 后端 + 数据库 + 配图流水线**的应用。

## 3. 现有代码模块清单（VERIFIED）

| 类别 | 模块 | 规模 |
|---|---|---|
| 应用入口 | `app/main.py` | 162 行，20 个 router |
| 存储层 | `app/db.py` | 2014 行，26 张表，单连接 + `threading.Lock`，WAL |
| 业务核心 | `app/core/*` | 33 个模块（AI 讲解、OCR、倒计时、等级、记忆宫殿、SM-2 复习…） |
| API | `app/routers/*` | 20 个路由模块 |
| **配图流水线** | `backend/tools/` | `fetch_word_images.py`（原词直搜 + tags 校验）、`search_word_images.py`（原词 + 场景短语）、`gen_word_images.py`（AI 兜底）、`audit_word_images.py`（多轮视觉审核）、`final_audit.py`（终审）、`fill_icon_images.py`（词卡兜底）、`cleanup_word_images.py`（按审核结果清理） |
| 人工审核 | `app/routers/image_review.py` | 108 行，`/api/images` 前缀；待审池排除已判定项 + `COALESCE` NULL 安全 + 人工优先显示 |
| 前端 | `frontend/*.html` + `assets/*.js` | 11 页 |
| 测试 | `tests/test_*.py` | 29 个 |

**已在代码中落地的工程规则**（与 `vocab-image-pipeline` skill 完全对应，VERIFIED）：
- `image_review.py` 的 `AUTO_PASS` 用 `COALESCE` 处理 NULL（skill 里的 SQL NULL 陷阱）；
- 待审池 `image_manual IS NULL`（skill 里的"死循环 bug"修复）；
- 最终显示 `image_manual=1 OR (image_manual IS NULL AND <自动通过>)`（人工优先）。

## 4. 现有数据库与数据结构（VERIFIED）

| 项 | 值 |
|---|---|
| 引擎 | SQLite，`journal_mode=wal`，`page_size=4096` |
| 表数 | 27（含 `sqlite_sequence`） |
| 文件 | `vocabflash.db` 10.35 MB + `-wal` 8.35 MB + 2 个历史 `.bak` |
| 完整性 | `PRAGMA quick_check` → **ok** |
| 行数 Top | `words` **11809**、`session_cards` 10737、`session_answers` 7713、`review_state` 2902、`study_sessions` 323、`daily_stats` 69 |

**核心表 `words`（22 列）**：
`id INTEGER PK AUTOINCREMENT`、`deck_id`、`word`、`phonetic`、`meaning`、`example`、`example_cn`、`example_video`、`mnemonic`、`exam_freq`、`in_zsb_syllabus`、
**配图相关**：`image_url`、`image_thumb`、`image_tags`、`image_query`、`image_audit`、`image_audit_note`、`image_audit2`、`image_prompt`、`image_source`、`image_manual`、`image_audit3`。
约束：`UNIQUE(deck_id, word)`。

其余 25 张表覆盖：复习状态、学习会话、答题记录、每日统计、教程、同义/翻译、短语、考试、错题、语法、练习、口语、自定义题、节奏日志。

## 5. 历史 ID 盘点（VERIFIED，只读查询）

| 项 | 结果 |
|---|---|
| 历史词条 | **11,809** 行 |
| ID 形态 | `words.id` 整数，AUTOINCREMENT，范围 **32925–44733**，`sqlite_sequence=44733` |
| 唯一性 | 由 `PRIMARY KEY` + `UNIQUE(deck_id, word)` 保证；**无重复 word_id** |
| 与资产关联 | `image_url = /wordimg/{words.id}.jpg` —— **图片以整数 ID 命名**，`static/wordimg/` 10,399 张 |
| 已用资产 ID | 无独立 `asset_id`；以"行 id + 文件路径"充当资产标识 |
| `WORD_000001` 风格 ID | **仅在旧目录 `D:\VocabLab\01-analysis\WORD_000001*.json` 存在**，新根内**无任何** `WORD_000001` 文件 |
| 现存 ID 登记机制 | **无独立登记表**，但**存在事实上的权威分配器**：SQLite `AUTOINCREMENT`（并发安全、单调、不复用） |

**结论**：旧设计假设"有 ID 无登记"，在真实项目里应改写为"**ID 由 DB 分配且唯一，缺的是字符串型稳定标识与义项级粒度**"。

## 6. 现有图片资产与 API 能力（VERIFIED）

| 指标 | 数值 |
|---|---|
| 总词 | 11,809 |
| 有图 | **10,246（86.8%）** |
| 来源分布 | `pixabay` 5,464 ｜ `pixabay_search` 3,909 ｜ `icon_or_card` 737 ｜ `ai` 136 ｜ 空 1,563 |
| 自动审核 | `image_audit=1` 6,610 ｜ `=0` 3,860 ｜ NULL 1,339 |
| 人工判定 | `image_manual=1` 869 ｜ `=0` 33 ｜ NULL 10,907 |
| 分牌组覆盖 | `zhuanshengben` 4229/4229（100%）｜`cet4` 3784/5186｜`zhongkao` 2233/2394 |
| 图片目录 | `backend/static/wordimg/` 10,399 个 jpg |

**已配置的外部服务（`.env`，键名已确认，值不打印）**：
`DEEPSEEK_API_KEY`（35 字符）、`BAIDU_OCR_API_KEY`（24）、`BAIDU_OCR_SECRET_KEY`（32）、`ZHIPU_API_KEY`（49）、**`PIXABAY_API_KEY`（34）**。
→ **Pixabay 通道在本项目中已配置可用**；本轮按要求**未调用**。

运行态：`http://127.0.0.1:8300/` 已在运行（uvicorn `app.main:app`，PID 15028），首页 200，`/api/sessions/start` 正常返回（77 卡）。

## 7. 协议与 SOUL 基线核对（VERIFIED）

| 项 | 期望 | 实际 | 结论 |
|---|---|---|---|
| `PROTOCOL.md` | V1.5.5 `37d8985f…c76fe` | `D:\VocabLab\PROTOCOL.md` 42074 B `37d8985f737bad94…` | **一致**，但**不在项目根** |
| `CARD_SPEC.md` | V1.1.1 `b03bd3eb…` | `D:\VocabLab\CARD_SPEC.md` 7113 B `b03bd3ebea8a56ef…` | **一致**，但**不在项目根** |
| SOUL ×7 | 各角色哈希 | 02 `0cd4bd3d…`、03 `2d5747c1…`、04 `78c20b7f…`、05 `05c32bcb…`、06 `962b7010…`、07 `3de6b6c3…`、08 `832a0c46…` | **全部一致** |
| default SOUL | `27424ada…` | `27424ada06cae856…` | **一致** |
| profile.yaml / 模型 / API Key / MCP | 本轮禁改 | 未检查内容亦未修改 | 未变更（本轮未触碰） |

**待决策**：协议是继续留在旧目录作外置规范，还是迁入项目根（**需你授权**，本轮不得复制/新建）。

## 8. 原 PHASE 4A 设计的适用性评估

| 原设计结论 | 在真实项目下是否成立 |
|---|---|
| "项目只有 Markdown，无代码、无数据库" | ❌ **错误**。真实项目有 20 路由 FastAPI + 27 表 SQLite + 10,399 张图 + 29 个测试 |
| "缺 `db_schema.json`，需先设计 schema" | ⚠️ **口径错误**。schema 早就存在（`db.py` 2014 行 DDL），缺的是**可机读的 schema 描述**与**义项/资产级新表** |
| "ID 登记需新建 JSON 登记表" | ⚠️ **可能重复造轮子**。DB `AUTOINCREMENT` 已是并发安全的唯一分配器 |
| "SQLite 是推荐选型" | ✅ **成立且已在使用**（WAL 已开，integrity ok） |
| "需要新建策略变更日志" | ✅ **成立**（现有 `image_audit*` 是审核标记，不是换层审计） |
| "08 唯一写库" | ⚠️ 现状是 FastAPI 单进程共享连接写库，需明确"只有 08 的调用路径可写正式资产表" |
| 三份文件路径 `_state/...` | ⚠️ 新根无 `_state/`；且 JSON 与 DB 双份状态会带来一致性风险 |

## 9. 复用 / 适配 / 新建 / 无法判断

### 9.1 可以直接复用（VERIFIED 已有实现）
| 能力 | 现有实现 |
|---|---|
| 词库与词义存储 | `words` 表（11809 行，含中文释义/例句/搭配位） |
| 配图抓取（原词直搜 + tags 校验） | `tools/fetch_word_images.py` |
| 场景短语检索 | `tools/search_word_images.py` |
| AI 生图兜底 | `tools/gen_word_images.py` |
| 多轮视觉审核 | `tools/audit_word_images.py`、`final_audit.py` |
| 词卡兜底 | `tools/fill_icon_images.py` |
| 人工审核（NULL 安全 + 排除已判定 + 人工优先） | `routers/image_review.py` |
| 图片存储与静态服务 | `static/wordimg/` + `/wordimg/{id}.jpg` |
| 学习会话 / 复习调度 | `db.py` + `routers/study.py` + `fsrs`/sm2 |
| 外部服务凭据 | `.env`（含 PIXABAY_API_KEY） |
| 回归测试 | `tests/test_*.py` 29 个 |

### 9.2 需要适配（有基础但要改）
| 项 | 现状 | 需要做什么 |
|---|---|---|
| 策略枚举 | 代码里实际是 `pixabay / pixabay_search / icon_or_card / ai` | 映射到协议 §1 的 `REAL_PHOTO / SCENE_SEARCH / PROGRAMMATIC_CARD / AI_GENERATION`（**加映射层，不改历史值**） |
| 审核状态 | `image_audit / image_audit2 / image_audit3 / image_manual` 四标记 | 补 `verification_status` / `evidence_status` 语义层（可用视图或新列，需迁移授权） |
| ID | `words.id` 整数 | 若需 `WORD_000001` 形态，增加**只读映射视图**而非新登记文件 |
| 写库路径 | 任意 router 可写 | 收敛为"仅 08 调用路径写资产表"（应用层权限） |
| 资产元数据 | 散在 `words.image_*` 单表 | 拆分三类资产元数据（实拍/词卡/AI 各自字段），或新建资产表 |
| 协议位置 | 在旧目录 | 迁入项目根或建立引用（待授权） |

### 9.3 确实缺失，需要新建
1. **义项级（sense）模型**：现库只有"词"，没有 `sense_id` / `sense_seq` / `photoability` / `definition_full`。这是协议 §2 的核心，必须新建表。
2. **策略变更审计**：无 append-only 换层日志（现有 audit 标记 ≠ 换层记录）。
3. **资产版本与幂等键**：无 `asset_id` / `version` / `sha256` / `UNIQUE(task_id,sense_id,sha256)`。
4. **批次报告**（12 项指标）落盘。
5. **可机读 schema 描述**（`db_schema.json`）与迁移脚本。
6. **任务状态机**（PENDING…HUMAN_REJECTED）在 DB 中的落地表。

### 9.4 暂时无法判断（UNKNOWN）
- 目标是要"扩展现有 VocaFlash"，还是"在其旁边建 VocabLab 子系统"（影响是否动核心表）。
- `words` 的 22 列是否允许迁移（加列/拆表）——需要你明确授权边界。
- 10,399 张图是否都要纳入资产化，还是仅专升本 4,229。
- 协议要求的 `sense` 粒度是否与前端现有"一词一卡"模型冲突。

## 10. 新的 PHASE 4B–4E 建议（替代原计划）

> 原 4B（在空目录建 JSON 登记表 + 新建 SQLite）**停止**，理由：会与现有 DB 形成双份事实源。

| 阶段 | 内容 | 前置 |
|---|---|---|
| **4B′** | **只读 schema 快照**：从 `db.py` + `PRAGMA table_info` 生成 `db_schema.json`（描述现状，不建库） | 本报告批准 |
| **4C′** | **增量迁移设计**（新表：`senses`、`sense_evidence`、`assets_v2`、`assets_real_photo/card/ai`、`strategy_changes`、`task_state`、`batch_reports`），只加表不改旧列；先在**影子库副本**上跑 | 4B′ + 迁移授权 |
| **4D′** | **ID 策略定稿**：优先"整数 id 为权威 + 视图输出 WORD_xxxxxx"，或新增 `word_registry` 表；**不建 JSON 登记文件** | 需你选型 |
| **4E′** | **08 写库路径收敛** + 幂等/版本 + 12 项报告；用现有 29 个测试做回归门 | 4C′ |

## 11. VERIFIED / INFERRED / UNKNOWN 汇总

- **VERIFIED**：目录结构、20 路由、27 表、11809 词、10246 图、来源/审核分布、10,399 图文件、29 测试、`.env` 五密钥、WAL + integrity ok、协议与八 SOUL 哈希、8300 运行中。
- **INFERRED**：现有 `tools/*` 即 skill 所述流水线；`image_review.py` 即人工兜底；协议需与现有 `image_*` 语义做映射层。
- **UNKNOWN**：项目定位（扩展 vs 旁挂）、是否允许改 `words` 表结构、资产化范围、sense 粒度与前端模型冲突、Pixabay 配额。

## 12. 本轮实际修改文件清单

| 文件 | 动作 |
|---|---|
| `PHASE4A-ROOT-REVALIDATION.md`（本文件） | **新建**（项目根内首次创建，未覆盖任何历史文件） |

**无源代码修改、无数据库写入、无业务数据修改、无协议/SOUL 改动、未调用 Pixabay/生图 API、未批量处理词汇。**
所有 DB 访问均为 `file:...?mode=ro` 只读连接；`quick_check` 为只读 PRAGMA。

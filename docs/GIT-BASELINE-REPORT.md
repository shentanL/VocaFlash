# GIT-BASELINE-REPORT.md — 本地版本控制基线

日期：2026-11-04　　项目根：`D:\VocaFlash-完整可运行版-20260906\VocaFlash`
性质：**只建立本地 Git，不连接任何远程、不 push、不删除任何文件。**

---

## 1. 初始化前检查

| 检查项 | 结果 |
|---|---|
| 当前目录确实是项目根 | ✅ 含 `backend/` `migrations/` `start.bat` 等 |
| 是否已有 `.git` | ❌ 不存在（`fatal: not a git repository`），可安全初始化 |
| 是否已有 `.gitignore` | ✅ 存在，38 行 / 595 B，**未覆盖，只做追加** |
| 是否存在其他 VCS 目录 | ❌ 无 `.hg` / `.svn` |
| 项目规模（全量） | **25,895 个文件 / 929.6 MB** |
| 大型运行时资产 | `backend/static/wordimg/` 10,399 张（390 MB） |
| 数据库文件 | `vocabflash.db` 9.9 MB + `-wal` 8.0 MB + **7 个历史 `.bak_*` 备份**（最大 9.9 MB） |
| 未识别的用户/交接文件 | `VocaFlash-配图工程.zip`（595 KB）、`_export_image_pipeline/`（20 个文件，你本地解压所得）、根目录 20 张 `shots_*.png` / `_*.png` 开发截图 |

## 2. `.gitignore` 增量规则（只追加，不覆盖）

保留原有 38 行全部内容，追加以下规则：

| 类别 | 规则 | 挡住的内容 |
|---|---|---|
| 全局密钥 | `.env` `.env.*` `*.pem` `*.key` `*_rsa` `id_ed25519*` | 原规则只挡 `backend/.env` |
| SQLite 运行时 | `*.db-wal` `*.db-shm` `*.db-journal` `*.db.bak*` `*.sqlite3-*` `*.db3` | WAL/SHM 与 7 个历史库备份 |
| 迁移中间物 | `migrations/_work/` | 副本库 13.6 MB + 审阅输出 |
| 外部副本 | `_export_image_pipeline/` `VocaFlash-配图工程.zip` `*.zip` | 交接包与其解压副本 |
| 大图资产 | `backend/static/wordimg/` | 390 MB / 10,399 张 |
| 派生与缓存 | `backend/tmp/` `.cache/` `.pytest_cache/` `node_modules/` `*.log` | kb_*.json 等 13 MB |
| 历史数据快照 | `backend/app/data/backup_vocab/` `*.bak` `*.bak_*` | 20 MB 词库快照 + 7.35 MB 旧备份 |
| 根目录开发截图 | `/shots_*.png` `/_*.png` | 4.98 MB 截图 |

> 说明：以上文件**全部保留在磁盘**，只是不进 Git。

## 3. 暂存区审查（提交前）

| 项 | 数值 |
|---|---|
| 暂存文件数 | **1,214** |
| 暂存总大小 | **39.9 MB** |
| 危险后缀（`.db` / `-wal` / `.zip` / `.env` / `uploads/` / `wordimg/` / `.venv/` / `_export_image_pipeline`） | **0** |
| 单文件 >1 MB | 19 个（最大 `word_collocations.json` 2.2 MB，属业务数据） |

### 敏感信息扫描（只报文件名，未输出任何值）
| 检测项 | 命中 | 处置 |
|---|---|---|
| `sk-…`（OpenAI 风格） | 0 | — |
| `AIza…`（Google API） | 0 | — |
| `Bearer …` | 0 | — |
| `-----BEGIN … PRIVATE KEY-----` | 0 | — |
| 赋值型 `api_key/secret/token/password` | 5 个文件 | **人工逐条复核：全部是占位符或 `os.getenv` 读取**（如 `BAIDU_OCR_API_KEY=你的APIKey`），非真实密钥 |
| **`.env` 中 5 个真实密钥值反查被跟踪文件** | **0 命中** | 无泄漏（比对 `DEEPSEEK/BAIDU×2/ZHIPU/PIXABAY` 五个真实值，均未出现在任何被跟踪文件中） |

## 4. 基线提交

| 项 | 值 |
|---|---|
| commit | `fd209fe9718a60b6908379b9c5d69b9bc78d27d6` |
| 作者 | shentanL <shentanL@users.noreply.github.com> |
| 时间 | 2026-11-04 17:19:01 +0800 |
| 说明 | `chore: establish VocaFlash pre-4C baseline` |
| 分支 | `main` |
| 远程仓库 | **无**（`git remote -v` 输出 0 行） |
| 跟踪文件 | **1214** |
| 对象体积 | count: 1285 / size: 33.71 MiB / in-pack: 0 / packs: 0 / size-pack: 0 bytes / prune-packable: 0 / garbage: 0 / size-garbage: 0 bytes |
| 提交后 `git status --short` | **0 行（工作区干净）** |
| 被忽略路径 | 79 个 |

## 5. 本轮未做的事

- 未连接远程、未 `push`、未上传任何代码。
- 未删除、未移动任何未被跟踪的文件。
- 未提交 `.env`、任何数据库、WAL/SHM、用户上传、词图资产、词库快照。
- 未把 `_export_image_pipeline/` 当作正式源码纳入。

## 6. 待确认清单（已跟踪，但你可能想移出）

| 路径 | 原因 | 建议 |
|---|---|---|
| `backend/app/data/translate_sentences.full-913.bak.json` | 文件名含 `.bak`，被规则漏过（规则匹配 `*.bak` 结尾，此文件是 `.bak.json`） | 如不需要版本化，可 `git rm --cached` 后加规则 |
| `research/`（495 个文件，9.52 MB） | 真题抓取/整理语料（含 pdf/txt/html） | 建议保留（可追溯数据来源） |
| `backend/research/*.png`（2.2 MB 等） | 研究用截图 | 可保留或后续忽略 |
| `backend/app/data/word_collocations.json` 等 2.2 MB 级 JSON | 业务数据，前端依赖 | 建议保留 |

## 7. 结论

**PASS** —— 本地 Git 基线建立完成，可追溯、无远程、无密钥/数据库/用户数据入库，工作区干净，后续所有 4C 变更均可 `git diff` 审计与回滚。

> 注意：`git init` 之后，任何 4C 阶段的改动都可以先 `git stash` / 分支保护。建议迁移实施前 `git tag pre-4c-migration`。

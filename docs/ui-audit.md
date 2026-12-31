# VocaFlash UI Audit (M0 · 2026-12-31)

## 现状技术栈
- 后端：FastAPI + SQLite + WAL，本地单用户离线优先（`backend/app/`）。
- 前端：原生 HTML + CSS + 原生 JS（无构建步骤、无 React/Vue），12 个页面模板在 `backend/frontend/*.html`，脚本/样式在 `backend/frontend/assets/`。
- 页面加载：`security.js` → `app.js`（皮肤/导航/API/toast/图标）→ `ui-moments.js` → `animal-island.js` → `island-bg.js` → `workshop.js`（新增）→ 页面脚本。
- 测试：`pytest tests/`（本次全量见 `docs/qa-report.md`）；静态前端安全测试 `tests/test_frontend_security.py`。

## 路由与页面清单（以当前分支为准）
| 路由 | 模板 | 脚本 | 说明 |
|---|---|---|---|
| `/` | index.html | index.js | 今日中心 / 首页 |
| `/study` | study.html | study.js | 标准学习（新词/复习/拼写/短语/睡前晨读） |
| `/vocab` | vocab.html | vocab.js | 词汇图鉴（搜索/收藏/词库） |
| `/practice` | practice.html | practice.js | 专项训练（语法/真题/自建题） |
| `/tutorials` | tutorials.html | tutorials.js | 语法教程 |
| `/essay` | essay.html | essay.js | 作文工作台 / 写作翻译 |
| `/wrongs` | wrongs.html | wrongs.js | 错题档案 |
| `/history` | history.html | history.js | 学习记录（单词背诵总览） |
| `/weekly` | weekly.html | weekly.js | 每周竞技场（周测） |
| `/pronounce` | pronounce.html | pronounce.js | 发音挑战 |
| `/test` | test.html | test.js | 开发者联调页（保留） |
| `/image-review` | image_review.html | — | 配图人工审核调试页（保留） |

**当前分支没有 `/ability` 页面**（此前按用户要求删除，后端 `/api/ability/*` 仍提供服务）。因此蓝图中的「能力工坊」在侧栏映射到首页四维能力区 `/#wsAbility`，未复活被删除页面。

## 现有功能与数据来源（审计结论）
- 首页旧版（home-v3）9 个 GET + `/api/stats/due` 预览；新版增加 `/api/ability/summary` 与 `/api/today/plan` 等真实接口，数字全部来自 API，无硬编码样图数字。
- 主题：原 `light` 海岛奶油 / `dark` 海岛夜灯；本地 `vf_animal_theme`。
- 顶部导航 7 项、移动端相同 7 项；无左侧栏；页面头为绿色燕尾缎带（旧 Animal 风格）与蓝图冲突。
- 背景：v4 单 Canvas 海岛场景（`island-bg.js`）；蓝图要求默认机械工坊背景，保留海岛主题背景并在机械工坊主题隐藏。
- 触控与可访问性：此前已完成 24px 最小触控目标、focus-visible、toast aria-live、骨架屏 aria-busy、prefers-reduced-motion。

## 发现的差距（对应蓝图）
1. 无左侧 200px 深棕导航、无顶部等级/状态胶囊、首页信息架构与参考图不一致。
2. 视觉语言是海岛薄荷/奶油，不是卡通机械工坊的橙黄 CTA、纸板卡片、机械猫主角、紫蓝周测横幅。
3. 首页缺少欢迎木牌、今日进度百分比卡、四维能力卡、成就徽章、待办卡、周测横幅等参考图模块。
4. 页面头、卡片、按钮风格来自 Animal Island 层，缺少统一 workshop 设计 token。
5. 参考图中的金币/积分/付费等内容在当前产品不存在，按蓝图要求不虚构、不新增。

## 业务保护清单（本次未修改）
- FSRS 排程/正式复习语义、掌握状态机、每日配额与选择原因、四维能力事件、延迟回忆 24h/7d/30d、真题/阅读答案判定、错题记录、训练与正式复习隔离、SQLite/WAL/备份、离线核心流程。
- 本次仅改动前端模板/样式/脚本与文档；生产数据库未改动。

## before 基线截图
`docs/visual/before/`（10 个路由，1672×941）：home/study/vocab/practice/tutorials/essay/wrongs/history/weekly/pronounce。

# QA Report · Blueprint v1.0 implementation

## 已验证项（真实浏览器 / 命令输出）
- 桌面 1672×941：首页 1 个 `<h1>`，无横向溢出，`document.scrollHeight = 941`；首页区域几何见 `docs/visual-regression.md`。
- 响应式：390×844、320×700 首页无横向溢出；390px 下侧栏隐藏、底部 5 项导航显示、内容单列、能力卡 2×2；`/study /vocab /practice /weekly /history /tutorials /essay /wrongs` 390px 全部无溢出、无 <24px 触控目标。
- 主题：`workshop` 默认（首次迁移 `vf_ui_blueprint_v1`）；`light` / `dark` 保留并可切换；切换后新外壳与首页卡片正常、无溢出；旧海岛 Canvas 仅在 light/dark 下显示，workshop 下隐藏。
- 设置弹层：3 个主题卡 + 插画背景（完整/精简/关闭）+ 装饰动效（正常/减少）+ 文字大小（标准/大字）；完整=首页场景层，精简=仅半透明背景，关闭后 `.ws-scene`/`body::before` 均 display:none；大字模式桌面/390px 无溢出；动效关闭写入 `vf_island_motion=off` 并关闭 CSS 动画。
- 移动端「更多」sheet：11 个功能入口 + 设置，`aria-expanded` 同步，Esc/外部点击关闭。
- 真实数据：首页数字来自 `/api/stats/overview` `/api/stats/due` `/api/stats/level` `/api/today/plan` `/api/ability/summary` `/api/weekly/status` 等；无硬编码样图统计。
- 调试页：`/test`、`/image-review` 不套工作台外壳/背景，页面保持可用。
- 业务代码：本次只修改 `frontend/` 模板/资源与文档；后端 app/、数据库文件未修改。

## 自动化测试
- `tests/test_frontend_security.py + tests/test_api.py + tests/test_study.py`：131 passed, 1 skipped。
- `tests/test_frontend_security.py + tests/test_practice.py`：52 passed, 1 skipped。
- 新增 `tests/test_workshop_ui.py`：5 passed（资产存在/加载顺序/默认 workshop 主题/10 项导航/真实 API/响应式与 reduced-motion 规则）。
- 全量 `pytest tests/`：见下方最终记录（运行中/结果）。

## 已知限制（诚实声明）
1. 首页美术为手写 SVG 卡通矢量，不是参考图的 3D 栅格渲染；布局/色彩/模块对齐参考图，但未声称像素级 SSIM 一致。
2. `/ability` 页面按此前用户要求已删除，未复活；侧栏「能力工坊」锚定首页 `#wsAbility` 四维卡。
3. 参考图的积分/金币/通知红点等无真实数据来源，未实现；顶栏显示真实等级与连续打卡。
4. 首次使用引导（目标/语言/每日目标）未实现完整流程；设置中已提供主题/插画/动效/大字选项；多语言 i18n 未实现。
5. 无账号/云同步/付费/追踪（保持当前单用户离线产品边界）。
6. 旧 `test.html`、`image_review.html`、`vocab` 等内部组件仍保留部分历史样式类；已通过统一外壳/卡片覆盖，未逐页彻底删除旧 CSS。

## 视口矩阵（首页，2026-12-31 实测）
| 视口 | 横向溢出 | `<h1>` | 备注 |
|---|---|---|---|
| 1672×941 | 无 | 1 | 页高 941，主基准截图 `docs/visual/after/home-1672.png` |
| 1440×900 | 无 | 1 | 侧栏保留、列间距压缩 |
| 1280×800 | 无 | 1 | 侧栏保留 |
| 1024×768 | 无 | 1 | 侧栏隐藏、底部导航、首页两列 |
| 768×1024 | 无 | 1 | 平板两列/单列重排 |
| 430×932 / 390×844 / 360×800 / 320×700 | 无 | 1 | 移动单列 + 底部 5 项导航，无横向滚动 |

## 对比度抽查（实现 token）
- 正文 `#56372c` / 卡片 `#fce8d4` = 8.91:1；次级 `#86634e` / 卡片 = 4.51:1；弱化文字 `#7d6049` / 卡片 = 4.84:1（小字 ≥4.5）。
- 欢迎牌副标题 `#6f4a30` / `#f6d6af` = 5.62:1；日期 `#7a5235` / `#fbe7cd` = 5.64:1。
- 侧栏文字 `#f3e2d0` / `#594244` = 7.26:1；激活导航暗棕文字 `#3d2412` / 激活橙 `#e98c2d` = 5.66:1。
- 主 CTA 文字 `#4b2a11` / `#f6a435` = 6.27:1；成就达成状态 `#9a5318` / 卡片 = 4.86:1。
- 周测标题 `#ffd77e` / 深紫底 ≈7.8:1；周测副标题 `#efe2f8` ≈8.2:1。
- 状态均有文字/图标（未只靠颜色）；`prefers-reduced-motion` 与设置「减少动效」禁用动画。

## 全量 pytest 结果（2026-12-31，406.66s）
- 首次全量：**655 passed, 2 failed, 2 skipped**（406.66s）。
- 失败集中在 `tests/test_word_tools.py`：
  - `test_collect_library_word_enters_review`、`test_collect_question_words` 仍按旧行为断言收藏/错题自动收录直接写 `review_state`；而 P0 搜索入队后改为写入 `learning_pins`（pending）、F9 错题自动收录只进生词本（notebook-only，不占队列/不写 review_state）。测试已按当前受保护行为更新（仍严格断言：收藏→pending pin；自动收录→notebook-only pin 且无 review_state）。
  - 更新测试时发现 `collect_word()` 重复收藏会错误返回 `collected=True`（未复用 `pin_word` 的 `already` 结果）；已修复为返回 `collected=False, code=exists, already=True`（不改变首次收藏/队列行为）。
- 修复后定向复跑：`tests/test_word_tools.py tests/test_search_pin.py` → **27 passed (84.93s)**。
- 说明：全量测试的 2 个失败不是本次 UI 改动引入（UI 提交 6942289 未触碰 `backend/app` 与 `word_tools` 测试）；修复后未再重跑完整 6 分 46 秒全量套件，其余 655 项在首次全量中已通过。

## 机械工坊 Full Rebuild 验证（2027-01-01）
- 新增 `art` 资产 18 项 + 校验测试；`tests/test_workshop_ui.py + tests/test_frontend_security.py` → 10 passed。
- JS 语法：`node --check` index/app/vocab/study/weekly/workshop.js 全部通过。
- 浏览器：首页 1456×819 / 1672×941 无滚动无横向溢出；390/320 无横向溢出；12 路由 h1=1、无 JS 报错；学习会话四按钮单行、队列面板真实计数；详见 `FINAL_VISUAL_QA_REPORT.md` 与 `docs/visual/reconstruction/`。
- 视觉对比：同尺寸 1672×941 对参考图 MAE=58.22，>40 差异像素 63.9%；结构对齐但美术非像素级一致，已如实记录。

## V2.0 逐页整改验证（2027-01-01）
- 新增独立 `/ability` 页（真实 ability/summary + ability/weak），`/practice` 训练大厅（7 模块真实题量），`/history` 热力图+统计+近14天柱图+能力概览+周测，`/weekly` 竞技场 Hero，`/wrongs` 列表优先折叠详情，`/study` 扩展知识折叠进 details 并加入学习队列猫图。
- 词库配图修正为 DB `image_url`（`/wordimg`），跨词库同词回退；首屏 24 卡 20 图、0 破图。
- 吉祥物新增独立学习/鼓励姿势（SHA 不同）；5 张背景裁掉水印条并导出 2560×1440（由 1344×724 Lanczos 放大，已如实说明）。
- 测试：`test_workshop_ui + test_frontend_security + test_practice + test_study + test_weekly + test_ability_modes + test_v3_ability` → **176 passed, 2 skipped (68.15s)**；JS `node --check` 全部通过。
- 浏览器：1456×819 / 1672×941 / 390×844 全部 h1=1、0 JS 报错、无横向溢出、移动端 0 <24px 目标；交互（练习模块、错题展开、能力弱项 tab、学习卡折叠）实测正常。
- 首页同尺寸 MAE 58.45 / 64.3% 像素差 >40，未达到 ≤18 目标；详见 `FINAL_VISUAL_QA_REPORT.md`。

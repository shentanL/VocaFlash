# VocaFlash Route & Behaviour Map

| 路由 | 主要模块/交互 | 关键 API（已验证存在于代码） | 本次 UI 变更 |
|---|---|---|---|
| `/` | 今日进度、开始学习 CTA、今日任务、四维能力、成就、待办、每周竞技场、学习记录热力图、起点诊断/路径打卡、词库切换、恢复未完成会话 | `/api/stats/overview` `/api/stats/due` `/api/stats/level` `/api/stats/history` `/api/exam-countdown` `/api/path/stages` `/api/path/status` `/api/today/plan` `/api/weekly/status` `/api/ability/summary` `/api/sessions/pending` | 全新 workshop 首页布局；事件 ID `ctaWords` `deckChips` `diagBtn` `startStage` `questDone` `resumeZone` 保留 |
| `/study` | 新词/复习/拼写/短语；会话开始、作答、暂停恢复 | `/api/sessions/*` `/api/phrases/*` `/api/rhythm/*` | 统一 workshop 外壳 + 纸板卡片；学习逻辑未改 |
| `/vocab` | 搜索、词库筛选、收藏/生词本、词卡 | `/api/decks` `/api/words/*` `/api/words/collect` `/api/learning/pins*` `/api/vocab/detail` `/api/ai/explain/word` | 统一外壳/卡片；保留原有搜索与收藏行为 |
| `/practice` | 语法专题、真题、自建题；闯关/组卷/答题 | `/api/practice/*` `/api/grammar/*` `/api/ai/judge` | 统一外壳/卡片；练习会话与记录未改 |
| `/tutorials` | 语法教程、长难句、教程进度 | `/api/grammar/tutorials*` `/api/grammar/reference*` `/api/ai/explain/*` | 统一外壳/页头 |
| `/essay` | 作文模板、句型升级、AI 批改 | `/api/wt/*` `/api/ai/essay/review` | 统一外壳/页头 |
| `/wrongs` | 错题/错词筛选、批量、OCR、解析 | `/api/wrongs*` `/api/grammar/*` `/api/ai/explain/wrong` | 统一外壳/卡片；未改变掌握规则 |
| `/history` | 单词背诵总览、历史日期列表 | `/api/stats/history_words` | 统一外壳/页头 |
| `/weekly` | 周测状态、历史测评、待补救词 | `/api/weekly/status` `/api/weekly/start` `/api/weekly/history` `/api/weekly/remediation` | 统一外壳；未改周测规则/隔离 |
| `/pronounce` | 音标/发音评分/语音 | `/api/decks` `/api/phonetics*` `/api/speech/*` | 统一外壳；移动端放入「更多」 |
| `/test` `/image-review` | 开发/审核调试页 | 内部 | 不套用工作台外壳/背景，保持纯页面 |

## 全局 UI 行为（`app.js` + `workshop.js`）
- 主题：`workshop`（默认，机械工坊）、`light`（海岛奶油）、`dark`（海岛夜灯）；首次运行迁移到 `workshop`，之后尊重用户本地选择。
- 左侧栏 10 项 + 设置；移动端底部 5 项（今日/学习/词库/训练/更多），「更多」sheet 包含全部页面 + 发音挑战 + 设置。
- 设置与主题弹层：主题卡、插画背景（完整/关闭）、装饰动效（正常/减少）、文字大小（标准/大字），存 `vf_ws_illus` / `vf_ws_motion` / `vf_ws_font`。
- 顶栏：真实等级 `/api/stats/level`、真实连续打卡 `/api/stats/streak`、主题/音效按钮。
- 无新增付费/积分/登录/云同步/追踪。

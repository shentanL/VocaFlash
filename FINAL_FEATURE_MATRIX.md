# FINAL_FEATURE_MATRIX

> 状态定义：VERIFIED=代码+测试/实测；IMPLEMENTED=代码在但验证不足；PARTIAL=只完成一部分；MISSING=没有；BLOCKED=受外部条件限制。
> 依据：2026-12-05 测试、接口实测、浏览器实测。禁止把「界面存在」等同「功能完成」。

## 一、学习核心

| 功能 | 状态 | 证据 | 缺陷/边界 |
|---|---|---|---|
| 标准学习会话 | VERIFIED | 500+ 测试；线上会话 489 | — |
| 每日配额（专升本 30/70、一轮 50） | VERIFIED | `plans.py` + 配额测试；今日中心显示目标/完成 | 复习是每轮基准不是每日硬上限（产品语义） |
| 新词跨轮扣减 | VERIFIED | `new_learned_today` + 结算台账测试 | — |
| 到期复习 FSRS | VERIFIED | `review_state` 3,677 行；回归测试 | 未替换 FSRS，沿用 |
| 老词回访 | VERIFIED | 回放槽测试 4 项 | 15% 配额、≥10 张才启用 |
| 补足卡/续接会话 | VERIFIED | 会话 717/726 恢复实测 | — |
| BOOST/COOLDOWN | VERIFIED | 配额单测 | 日上限满时不额外加新词（待拍板） |
| 抽词可解释 | VERIFIED | `selection_reason` + `/why` 实测 | 解释为规则标签，不是因果学习效果 |
| 掌握状态机 | VERIFIED | `test_v3_mastery` 6 项 | 历史 `mastered=1` 回填为 legacy |
| 结算幂等 | VERIFIED | `daily_settlements` + 审计 error=0 | 330 条历史未结算会话属旧数据 |

## 二、四维能力（V3）

| 功能 | 状态 | 证据 | 缺陷/边界 |
|---|---|---|---|
| 四维分账 | VERIFIED | `ability_events` / `word_ability`；页面实测 | — |
| 基础词义四选一 | VERIFIED | `test_v3_ability` | — |
| 中译英（严格全等） | VERIFIED | 同上 | 未做拼写错误分类（只对/错） |
| 听音写词 | PARTIAL | 有 TTS 发音 | 无固定音频源/音频元数据/失效处理 |
| 例句语境 | VERIFIED | 生成/判分测试 | — |
| 一词多义 | VERIFIED | `test_ability_modes`（真实释义拆义项） | 义项来自词典字符串，未做人工义项库 |
| 词性判断 | VERIFIED | 同上 | 词性来自释义前缀 |
| 近义辨析 | VERIFIED | 同上（1451 组真实近义词） | 只取二元组 |
| 词形变化 | VERIFIED | 同上（1270 组词形） | 只考派生形式 |
| 真题完形专项 | VERIFIED | 同上（80 道可判分真题） | 取材于真题库，非自编 |
| 薄弱词回灌 | VERIFIED | ① 专项训练选词薄弱优先 ② 每日背单词队列以额外卡（≤2 张、不占配额、不改 FSRS）进入，`WEAK_BOOST` 可解释；两项均有单测 | 只回灌 recall/meaning 两维，未做维度间隔上限 |
| 音频固定源 | MISSING | — | 目前 TTS；无 Oxford/Cambridge 合法音频源接入 |

## 三、延迟记忆与阅读

| 功能 | 状态 | 证据 | 缺陷/边界 |
|---|---|---|---|
| 24H/7D/30D 排期 | VERIFIED | 777 条测试、411 到期；`test_v3_ability` | — |
| 未测不计分母 | VERIFIED | delayed 测试 | — |
| 30D 效果证据 | BLOCKED | 30D 实测样本 0 | 需真实时间积累，不能伪造 |
| 阅读真题判分 | VERIFIED | 103 篇/527 题，页面实测 | 只有阅读选择 |
| 阅读错因（人工选择） | VERIFIED | `reading_causes` + 接口/页面 | 未自动推断，需用户点选 |
| AI 解析草稿 + 证据核验 | IMPLEMENTED | 真实生成 1 条 `ai_draft`，证据已核验 | 无人工审核、无全量解析；状态明确标草稿 |
| 阅读错因自动归因 | MISSING | — | 只做人工标签，不做「答错=不会某词」的武断推断 |

## 四、练习与内容

| 功能 | 状态 | 证据 | 缺陷/边界 |
|---|---|---|---|
| 语法题库 | VERIFIED | 1,173 题（含 111 教程题），测试守门 | 17 道填空未并入（引擎只支持选择） |
| 真题题库 | VERIFIED | 44 套/206 段/1,739 题；残缺清零 | 2012–2016 浙江卷缺 3 段；无逐题解析 |
| 错题本 | VERIFIED | wrong_questions 表 + 页面 | 错题重练入口已有 |
| 生词本生命周期 | PARTIAL | 自动收录/退出机制、阈值修正 | 历史 70% 占比需时间回落 |
| 睡前/晨读复盘 | VERIFIED | palace 路由/测试 | — |

## 五、体验与工程

| 功能 | 状态 | 证据 | 缺陷/边界 |
|---|---|---|---|
| 四主题 | VERIFIED | 暗耀/樱花/科技/玫瑰金，能力页四主题无溢出 | 未逐页做像素级视觉审计 |
| 响应式 | VERIFIED | 320/360/390/430/768/1280 × 首页/学习/练习/能力，无横向溢出 | 320 下装饰元素越界但被裁切 |
| 今日学习中心 | VERIFIED | `/api/today/plan`；能力页 6 格卡片 + 首页主卡提示条（延迟/薄弱/详情链接）实测 | 口径见 LEARNING_ENGINE_SPEC；无定时提醒 |
| 单元/接口测试 | VERIFIED | 全量 pytest（见 FINAL_TEST_REPORT） | — |
| CI | IMPLEMENTED | `.github/workflows/ci.yml` | 本机未在 GitHub Actions 实跑（无远端触发） |
| E2E | PARTIAL | HTTP 冒烟 17/17；浏览器人工脚本 | 无 Playwright 自动 E2E |
| 并发/性能 | VERIFIED | 并发测试 2 项；perf 脚本输出 P50/P95 | SQLite 单写锁，不支持高并发写 |
| 备份恢复 | VERIFIED | 备份→恢复→逐表比对 identical=true | 需手动执行脚本 |
| 安全自检 | VERIFIED | 密钥扫描 PASS、无敏感文件入库 | 无第三方依赖漏洞扫描（pip-audit 未跑） |
| 安装包 | MISSING | — | 目前脚本启动，不是安装程序 |

## 六、缺口优先级

- **P0（影响学习正确性）**：无已知 P0；听力固定音频、薄弱回灌队列属 P1。
- **P1**：音频源、薄弱词进每日队列、阅读解析人工审核流程、填空判分。
- **P2**：首页今日中心、E2E 自动化、依赖漏洞扫描、安装包。
- **BLOCKED**：30D 长期效果、人工审核解析（需要人或时间）。

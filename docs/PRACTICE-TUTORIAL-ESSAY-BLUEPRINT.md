# VocaFlash 练习 / 教程 / 写作 三页蓝图

> 版本：2026-11-25（静态资源 `r50`）
> 覆盖：`/practice` 练习中心 · `/tutorials` 语法教程 · `/essay` 写作翻译
> 数据与数字均取自当前生产库与数据文件，不是设计稿。

---

## 0. 三页定位

| 页面 | 文件 | 一句话定位 | 数据规模 |
|---|---|---|---|
| 练习 | `practice.html` + `practice.js`（1112 行） | 从"语法点"到"整套真题"再到"自己的题"，都在这练 | 语法 1071 题 / 真题 206 段 1739 题 |
| 教程 | `tutorials.html` + `tutorials.js`（1471 行） | 先读懂规则，再做随堂练习；配长难句与语法速查 | 28 篇（161 节）/ 长难句 12 / 速查 44 |
| 写作 | `essay.html` + `essay.js`（336 行） | 作文模板 + 翻译技巧 + 单词升级 + 万能句，最后 AI 批改 | 模板 9 / 技巧 10 / 升级 60 / 万能句 18 |

三页共享：一题一屏、即时反馈、点词查义、断点续学、错题本联动。

---

# 一、练习页 `/practice`

## 1.1 页面骨架

```
页面头（标题 + 副标题"按顺序练：先语法热身 → 再做真题 → 错了进错题本，明天再战"）
续学条（上次练到第 N / M 题，可一键接着做）
Tab 条：语法短题组 | 真题演练 | 自建题
   ↓
[tabBody]  当前 tab 的首页
[secZone]  真题题型下的段落列表（二级）
```

Tab 状态存在 URL `?tab=grammar|exam|custom`，刷新不丢。

## 1.2 Tab A：语法短题组

### 数据
`app/data/grammar_bank.json` → `{source, questions[1071]}`

| 维度 | 分布 |
|---|---|
| 考点数 | 26 类 |
| 最大三类 | 浙江真题·词汇语法 232 / 动词·时态 78 / 动词·非谓语 63 |
| 其后 | 词汇·固定搭配 61、句式·虚拟 54、词汇·词义辨析 53、词汇·短语动词 50、从句·定语 45、从句·名词性 40、词法·形副 39 |
| 难度 | 1 星 170 / 2 星 596 / 3 星 305 |

### 顶部三块信息
1. **汇总行**：题库共 1071 题 · 未做 X · 待复习 Y · 已做 Z
2. **薄弱考点行**（琥珀边框）：从错题本 `by_category` 取未掌握最多的 4 个，显示"XX · N 题待清"，点即选中该考点
3. **考点 chips**：全部考点（· 未做 N）+ 26 个分类 chips，各带"未做 N"

### 两种组卷

| 入口 | mode | 题量 | 文案 |
|---|---|---|---|
| 闪电 5 题 | `micro` | 5 | 卡壳时的最低启动门槛 · 约 2 分钟 |
| 标准 10 题 | `normal` | 10 | 先易后难，建立信心再上难度 |

另有"薄弱考点 → 同考点加练"传 `count=3`。

### 接口
```
GET  /api/practice/grammar/categories     考点列表
GET  /api/practice/grammar/status         每类 unseen / review / total
POST /api/practice/grammar/session        {category, mode, count?} → {session_id, questions, total}
POST /api/practice/grammar/session/{sid}/answer  {question_no, choice|rating}
```

## 1.3 Tab B：真题演练（2026-11-25 改为按题型）

### 分类规则（不看试卷，看题型）
前端 `refineExamType()` 按小节标题细分，因为原始数据三类混在 `cloze`、还有完形填空错挂在 `reading`：

| 判定 | 归入 |
|---|---|
| 标题含「七选五」 | `seven_five` |
| 标题含「选词填空」或 `Banked Cloze` | `banked` |
| 标题含「完形填空」 | `cloze` |
| 其余 | 原 `section.type` |

### 8 张题型卡（真实数据）

| 题型 | 段数 | 题量 | 年份跨度 |
|---|---|---|---|
| 阅读理解 | 88 | 527 | 2011–2025 |
| 完形填空（四选一） | 24 | 428 | 2012–2025 |
| 选词填空（15选10） | 19 | 190 | 2012–2025 |
| 七选五（句意还原） | 19 | 95 | 2012–2025 |
| 词汇语法 | 12 | 263 | 2011–2025 |
| 篇章问答 | 12 | 60 | 2017–2025 |
| 翻译 | 16 | 160 | 2017–2025 |
| 写作 | 16 | 16 | 2017–2025 |
| **合计** | **206** | **1739** | — |

### 三级导航
```
题型卡（段数 · 题量 · 年份跨度 · 说明）
  → 该题型段落列表（年份倒序，标"2025 年 · Part I Section B 选词填空"）
    → 点段直接开练（一题一屏）
```

### 接口
```
GET  /api/practice/exams                     试卷列表（含 sections[]）
POST /api/practice/exams/session             {source, section_id} → {session_id, questions, format, passage, options}
POST /api/practice/exams/session/{sid}/answer
```

`format` 三档：`choice`（四选一）、`banked`（选项池）、`selfcheck`（无选项，自评）。
`has_answer=false` 的段落前端标"部分无答案"。

### 直达链接
`/practice?tab=exam&source=<source>&section=<section_id>` —— 首页主任务跳转用，直接开练。

## 1.4 Tab C：自建题

| 能力 | 入口 | 接口 |
|---|---|---|
| 图片 OCR 导入 | 拍照/截图 | `POST /api/practice/custom/parse-doc` + `practice_ocr` |
| 文档导入（docx/pdf） | 上传 | `POST /api/practice/custom/parse-doc` |
| 题目勾选入库 | 识别后选择 | `POST /api/practice/custom/items` |
| 答案导入 | 上传答案图/文 | `POST /api/practice/custom/apply-answers` |
| 手动组卷 | 填空表单 | `POST /api/practice/custom/compose` |
| 编辑 / 删除 / 批量删除 | 列表行内 | `PATCH /api/practice/custom/{qid}` · `DELETE` · `POST /batch-delete` |
| 开练 | 选来源 | `POST /api/practice/custom/session` |

自建题支持题型标签（`qtype`），列表用 pill 区分，难度用圆点（`diffDotsHtml`）。

## 1.5 答题页（三 tab 共用）

### 结构
```
顶部：退出 + 题号进度 "3 / 10" + 题号条 qNav（已答变绿、可点击跳转）
短文区（真题 passage / 完形整篇，空格高亮为琥珀徽标）
题干 + 选项（choice / banked 选项池 / selfcheck 自评）
底部：上一题 / 下一题 / 进度条
提示区：hint、mnemonic（口诀）
```

### 判分
| 题型 | 判定 |
|---|---|
| choice（四选一 / banked） | 服务端比对 `correct_answer` |
| c2e / e2c / writing | 用户自评：记住了 / 没记住（`rating`） |

### 答后反馈
- 选项着色：正确标绿，你选错的标红
- 正确答案
- `explanation` 解析
- `mnemonic` 口诀（琥珀块）
- 译文（翻译题）
- **答错自动进错题本**，并把这题的生词收进生词本（明天复习）
- `tutorial_id` 存在 → "看对应教程"直达链接
- 音效 `sfx.play(correct|wrong)`，连对给鼓励 toast

### 续学
```js
progressSave("practice", {kind, sid, idx, total, src/sec/cat/mode})
```
页面顶部渲染"上次练到第 N / M 题"，点继续 → `POST /api/practice/session/{sid}/resume`，从未答题接着做（不重头）。

## 1.6 数据口径

| 指标 | 来源 | 含义 |
|---|---|---|
| 题库共 N 题 | `grammar/status.total` | grammar_bank 全量 |
| 未做 | `unseen` | 从未出现在任何会话里 |
| 待复习 | `review` | 做过且未掌握、到期待复习 |
| 已做 | `total - unseen` | 至少练过一次 |
| 错题待清 | `wrongs/stats.by_category.unmastered` | 错题本里该考点未掌握数 |

## 1.7 已知边界
- 真题自评题（篇章问答/翻译/写作）**没有 AI 判分**，靠用户自评；想要 AI 判分要走翻译模块或写作页
- 自建题 OCR 依赖图片质量，识别错需手动改
- 真题段落的空格是数字徽标（26、27…），不是下划线填空位

---

# 二、教程页 `/tutorials`

## 2.1 三种模式（同一入口）

| 模式 | 触发 | 数据 | 数量 |
|---|---|---|---|
| 语法教程 | 默认 | `grammar_tutorials.json` | 28 篇 / 161 节 |
| 长难句 | 顶部切换 | `long_sentences.json` | 12 条 |
| 语法速查 | `?tab=ref` | `grammar_reference.json` + `/reference/daily` | 44 条 + 每日一条 |

## 2.2 语法教程数据

| 字段 | 说明 |
|---|---|
| `id` | 教程编号 |
| `category` | 26 个考点（词法入门 / 词法·名词 / 动词·时态 / 从句·定语 / 句式·虚拟…） |
| `cefr` | A2 5 篇 / B1 19 篇 / B2 4 篇 |
| `level` | 中文档位（打基础 / 提分 / 冲高分） |
| `est_minutes` | 预计分钟数 |
| `formula` | 一句话公式 |
| `content` | 正文（28 篇全有） |
| `sections[]` | 161 节，逐节讲解 |
| `pitfalls` | 易错点 |
| `mistakes` | 常见错误例句 |

## 2.3 目录页

```
CEFR 档位筛选：全部 / A1-A2 打基础 / B1 提分 / B2 冲高分
分类分组：词法（蓝）/ 动词（金）/ 从句（粉）/ 特殊句式（夜）
每篇卡片：图标 + 标题 + CEFR 胶囊 + 预计分钟 + 完成状态（tut_done_*）
速览模式开关（tutSpeed，收起长讲解只看公式与要点）
```

## 2.4 阅读页

- 顶部：返回、教程标题、CEFR、进度条（滚动位置）
- 正文：formula 公式卡 → 分节讲解 → 例句（英文可点听）→ pitfalls 易错点 → mistakes 错例
- 底部：随堂练习区 `exZone`

## 2.5 随堂练习（关键规则）

```
GET  /api/grammar/tutorials/{id}/exercises           题目
GET  /api/grammar/tutorials/{id}/exercises/records   历史作答
POST /api/grammar/tutorials/{id}/exercises/answer    {q_idx, picked}
```

**永久锁定机制**：`records.done === true` 时不再允许重做，`renderExLocked()` 直接回显：
- 「已完成的练习 · 永久锁定」胶囊
- 得分 `score / total` + 正确率
- 每题你的答案、正确答案、选项逐条标注（✓正确答案 / ←你的选择）
- 解析 `explanation` 与口诀 `hint`

设计意图：第一次做才算真实诊断，做过的题再刷只是背答案，没有学习价值。

判分：填空类做归一化（`normFill`：去首尾空格、转小写、去末尾标点），选择类比对字母。

## 2.6 进度存储
```js
tut_done_{id} = "1"        // 完成标记（localStorage）
tutSpeed = "0" | "1"       // 速览模式
```
练习最好成绩另存 `exBest_{id}`（本地）。

## 2.7 AI 辅助（教程页三处）
```
POST /api/ai/explain/grammar   {concept}     讲解某个语法点
POST /api/ai/explain/wrong     {question,...} 解释你做错的题
POST /api/ai/sentence/judge    {sentence}    判断句子对错
```
无 Key / 失败 → 返回离线文案，不阻塞。

## 2.8 已知边界
- 教程完成状态只在**本地 localStorage**，换浏览器/清缓存即丢
- 随堂练习一旦提交不可重做（设计如此，不是 bug）
- 长难句仅 12 条，覆盖有限

---

# 三、写作页 `/essay`

## 3.1 定位
标题「写作翻译」，副标题：**翻译 30 分 + 写作 30 分 = 60 分 · 先背模板框架，再学技巧，最后上真题**

## 3.2 四个 Tab

| Tab | 数据文件 | 数量 | 内容 |
|---|---|---|---|
| 作文模板 | `writing_templates.json` | 9 | 议论文 / 书信 / 通知 / 图表 四类框架 |
| 翻译技巧 | `translation_skills.json` | 10 | 汉译英 / 英译汉技巧 |
| 单词升级 | `essay_word_upgrades.json` | 60 | 普通词 → 高级替换 |
| 万能句型 | `essay_universal_sentences.json` | 18 | 可套用的高分句 |

## 3.3 接口
```
GET /api/wt/templates        模板列表（brief）
GET /api/wt/templates/{id}   模板详情
GET /api/wt/skills           技巧列表
GET /api/wt/skills/{id}      技巧详情
GET /api/wt/upgrades         升级词表
GET /api/wt/sentences        万能句
POST /api/ai/essay/review    作文批改
```

## 3.4 内容页结构
- 模板：适用题型 → 段落框架（开头/主体/结尾）→ 可替换槽位 → 范例
- 技巧：原则 → 步骤 → 正误对照
- 升级词：`普通表达 → 高级表达`（60 组）
- 万能句：句式 + 使用场景

## 3.5 套用练习
`openTemplate` / `openSkill` → `loadEx(list, label)`：
- 一题一屏（`renderExIntro` → `renderExQ` → `renderExResult`）
- 填空/选择，`norm()` 归一化判分（同教程页）
- 完成后 `wt_done_{kind}_{id} = "1"`

## 3.6 AI 作文批改（核心）

```
POST /api/ai/essay/review
body: { essay: "全文（截断 1500 字）", prompt: "题目（截断 200 字）" }
```

**模型**：DeepSeek（`deepseek-chat` → 实际 deepseek-flash）

**评分维度**：内容 / 语言 / 结构 / 高级表达，四维 + 具体改法

**缓存**：`cache_key = f"e:{prompt前20}:{essay前40}"`，命中直接返回（`source: cache`），省钱

**离线兜底**（无 Key 或模型失败，`source: local`）—— 本地统计给建议：

| 检查 | 规则 | 提示 |
|---|---|---|
| 字数 | < 100 词 | 偏少，专升本建议 100–150 词 |
| 字数 | > 200 词 | 偏多，注意控制篇幅避免跑题 |
| 平均句长 | < 8 词/句 | 句子偏短，尝试从句/并列句合并 |
| 平均句长 | > 20 词/句 | 长句偏多，注意断句避免语法错误 |
| 全部正常 | — | 自查主谓一致、时态、冠词、拼写 |

返回结构：`{source: "ai"|"cache"|"local", kind: "essay", review: "文字点评"}`

## 3.7 已知边界
- AI 批改只返回一段文字点评，**没有结构化分数**（不输出 15/30 这种分数）
- 批改结果不落库，刷新即丢（只有缓存，无历史列表）
- 单词升级 60 组、万能句 18 条，覆盖有限，非全考点

---

# 四、三页共性机制

## 4.1 一题一屏
所有练习（语法 / 真题 / 自建 / 教程随堂 / 写作套用）都是单题单屏，答完才出下一题，避免长列表焦虑。

## 4.2 点词查义
正文/题干/选项里长度 ≥ 3 的实词自动包成可点词（`linkWords`），点开弹查词卡：
`/api/words/lookup` → 音标、释义、例句、真题频次、一键收藏生词本。

**2026-11-25 修复**：`linkWords` 改为按 HTML 标签分段，只处理标签外文本。之前会把 `<span class="passage-blank">` 里的 `span`/`class` 也包一层，导致标签被破坏、页面漏出 HTML 源码。

## 4.3 断点续学
统一 `progressSave("practice", {...})` 存 localStorage，页面顶部渲染续学条，点继续走后端 `resume` 从上次未答的题接着。

## 4.4 错题本联动
任何题答错 → 自动写 `wrong_questions`（带来源、考点、解析）→
- 练习页"薄弱考点"行读它排优先级
- 答错时把这题的生词收进生词本
- 错题可在 `/wrongs` 重练，掌握后从待清列表消失

## 4.5 音效与动效
`sfx.play("tap"|"correct"|"wrong"|"levelup")`；卡片 hover 抬升、答对绿色脉冲。可在设置里关。

## 4.6 AI 使用边界
| 场景 | 是否用 AI | 失败时 |
|---|---|---|
| 语法短题判分 | 否（本地答案比对） | — |
| 真题选择判分 | 否 | — |
| 真题自评题 / 无答案题 | 是（`POST /api/ai/judge`，2026-11-26） | 返回 `verdict=unknown` + 「AI 暂不可用，请对照参考答案自行判断」，绝不伪造判定 |
| 教程 AI 讲解/错题解释 | 是 | 显示离线文案 |
| 写作 AI 批改 | 是 | 本地字数/句长兜底 |
| 点词查义 | 否（词库） | 显示"未收录" |

---

# 五、数据资产清单

| 文件 | 条数 | 用途 |
|---|---|---|
| `grammar_bank.json` | 1071 题 | 语法短题组 |
| `grammar_tutorials.json` | 28 篇 / 161 节 | 语法教程 |
| `grammar_reference.json` | 44 条 | 语法速查 |
| `long_sentences.json` | 12 条 | 长难句 |
| `exam_bank.json` 等 4 个 | 206 段 / 1739 题 | 真题（8 题型） |
| `writing_templates.json` | 9 | 作文模板 |
| `translation_skills.json` | 10 | 翻译技巧 |
| `essay_word_upgrades.json` | 60 | 单词升级 |
| `essay_universal_sentences.json` | 18 | 万能句型 |

数据库表：`practice_sessions`（会话快照）、`practice_stats`（分类统计）、`wrong_questions`（错题本）、`custom_questions`（自建题）、`tutorial_ex_records`（随堂练习锁定记录）。

---

# 六、本轮变更（2026-11-25）

1. **真题改为按题型分**：入口从"选试卷"改成 8 张题型卡，跨年份集中刷同一题型
2. **七选五 / 选词填空独立成卡**：原数据混在 `cloze`，且 15 段完形填空错挂 `reading`，现按标题细分
3. **修复 `linkWords` 破坏 HTML 标签**：选词填空答题页不再漏出 `<span class="passage-blank" data-no="26">` 源码

---

# 七、待办（未实现，如实记录）

| 项 | 说明 |
|---|---|
| 真题 AI 判分 | 篇章问答/翻译/写作仍是自评，可接 `/api/ai/sentence/judge` |
| 写作结构化评分 | 目前只有文字点评，无分数 |
| 批改历史 | 不落库，刷新丢失 |
| 教程进度上云 | 仅 localStorage，换设备不保留 |
| 长难句扩容 | 仅 12 条 |
| 练习页统计口径 | 没有跨 tab 的统一"今日练习量"指标 |

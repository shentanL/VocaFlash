# VocaFlash — ADHD 友好的英语单词背诵 + 发音练习 + 浙江专升本备考

> 面向浙江专升本英语（150 分卷，目标 46→146）+ 四六级。ADHD 对症设计：短会话、即时反馈、心流记忆、数据驱动路径。
> 最后数据对齐：2026-09-06

## 📦 数据资产（真实可溯，全部离线内置）

| 资产 | 规模 | 来源 |
|---|---|---|
| 词库 | **11,717 词**：中考 2,394 · 专升本 **4,137** · 四级 5,186，全配音标/释义/例句，**2,486 词带 🧠 记忆法**（词根/谐音/联想/形近辨析） | KyleBing ∪ mahavivo 考纲并集（`scripts/build_vocab.py` 可重建） |
| 语法题库 | **1,071 题**（21 考点全覆盖 + 浙江真题·词汇语法 232 题，带答案/译文/解析/提示/口诀/难度/教程关联） | 52jingsai 系列 + 浙江考纲语法扩充（`scripts/build_grammar_bank.py`） |
| 真题库 | **44 套 1,739 题，99.7% 带答案**：浙江 2012-2025 官方卷（2024/2025 新题型 10 节 71 题完整覆盖）+ 翻译写作专项 + 山东 2011-2024 + 吉林 | 新东方在线等（`scripts/build_exam_bank.py` 可重新抓取） |
| 语法教程 | **28 篇**（浙江专升本语法考纲全覆盖：词法 8 类 + 动词 8 类 + 从句 3 类 + 句式 11 类，ADHD 化：口诀 + 易错坑 + 30 秒自测 + 生活化例句） | 考纲章节 + ADHD 编写 |
| 写作翻译 | 写作模板 + 翻译技巧 + 词句升级 + 万能句型 4 套数据 + **AI 作文批改**（DeepSeek） | `writing_templates.json` 等 4 文件 |
| 复习算法 | **SM-2 + FSRS**（Anki 现代算法，按稳定性/难度动态调间隔） | 内置 |

## 🧠 ADHD 对症设计（核心差异化）

| ADHD 痛点 | 对症方案（已实现） |
|---|---|
| 坚持不住长任务 | **短会话引擎**：15 卡封顶（5 新词 + 10 复习），5-7 分钟完成 |
| 启动困难（拖延） | **2 分钟微学习**：3 卡快闪，复习不足自动补新词，永远有卡可学 |
| 心流难以维持 | **跨会话心流记忆**：上次连对 ≥3 → 新词 +2；连错 ≥2 → 降量 + 建议休息 |
| 反馈延迟失去兴趣 | **即时反馈**：每题立刻判对错 + 连胜 + 口诀/解析 + 鼓励 |
| 记忆遗忘快 | **SM-2/FSRS 间隔重复**（FSRS 用稳定性+难度算到期日），21 天+ = 长期记忆 |
| 缺乏目标感 | **「46→146」学习路径**：8 阶段 + 10 题诊断定起点 + **量化通关**（每关按真实作答数据达标，不点一下就过） |
| 睡前/晨间低效 | **学习节奏**：晨新词 → 白天复习 → **睡前 10 分钟清顽固词**（睡眠巩固）→ 次日晨复盘 |

## 🚀 快速启动

```bash
cd backend
.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8300
```
浏览器打开 http://127.0.0.1:8300/（首页）/ 8300/docs（API 文档）
> 端口说明：Windows Hyper-V 保留 8000/8100，用 8300（已验证）。双击 `start.bat` 亦可。

## 🖥️ 功能页面（深色主题 · 零 emoji · 全 SVG 图标 · 手机端底栏）

| 页面 | 说明 |
|---|---|
| `/` 首页 | 今日问候 + 倒计时横幅 + 学习路径主卡（诊断/关卡进度）+ 到期/新词卡 + 继续学习 |
| `/study` 背单词 | 常规/微学习/拼写训练/热血打字四模式 + **学习节奏卡**（晨新词·复习·睡前顽固词·晨复盘）+ 顽固词清单 |
| `/practice` 练习 | **语法练习**（micro 5/常规 10 题，先易后难）· **真题练习**（44 套按省按题型）· **自建题库**（作业/试卷文档导入自动拆题 + 拍照 OCR + 答案文档导入 + 智能组卷 + 逐题校对） |
| `/tutorials` 教程 | 28 篇语法教程 + **ADHD 知识卡片流**（逐卡学习/例句点听/进度/速览）+ 课后习题 + 语法速查（含每日一句） |
| `/essay` 写作翻译 | 写作模板 + 翻译技巧 + 词句升级 + 万能句 + **AI 批改/润色**（DeepSeek） |
| `/wrongs` 错题本 | 练习/真题/自建题答错**自动入库** + 拍照 OCR（印刷体 ~99%）+ 重练（连对 2 次→掌握） |
| `/vocab` 词库 | 查词 + 收藏/生词本 + 真题考频 + 熟词僻义/高频词组/不规则动词/词形家族 + AI 讲解 |
| `/pronounce` 发音挑战 | 44 音素逐音素 + 例词跟读，**MFCC 评分 0-100 + mic_level 1-5** |

## 🔌 API 一览（按功能模块）

- **词库**：`GET /api/decks` · `GET /api/words/{deck}?limit=&offset=` · `GET /api/words/{deck}/search?q=` · `GET /api/vocab/detail` · `GET /api/zsb/{polysemy|irregular|phrases}` · `GET /api/words/exam-freq`
- **会话**：`POST /api/sessions/start`（normal/micro/bedtime/morning）· `POST /api/sessions/weak` · `POST /api/sessions/{id}/answer|finish|resume` · `GET /api/stats/{overview|daily|streak|due}`
- **发音**：`GET /api/speech/voices` · `GET /api/speech/audio?word=&voice=&rate=`（edge-tts 缓存）· `POST /api/speech/score`（MFCC 评分）· `POST /api/speech/warm`
- **音素**：`GET /api/phonetics` · `GET /api/phonetics/audio?ipa=`
- **练习**：语法（`categories|status|session` + answer）· 真题（`GET /api/practice/exams` + session + answer）· 自建（`custom` 列表/`parse-doc` 解析/`items` 添加/`apply-answers` 答案导入/`compose` 组卷/session/`{qid}` 校对）
- **教程**：`GET /api/grammar/tutorials` · `/{id}` · `/{id}/lesson`（卡片流）· `/{id}/exercises` + records · `follow-records` · `GET /api/grammar/reference` · `long-sentences`
- **学习路径**：`GET /api/path/stages`（8 阶段）· `GET /api/path/status`（量化通关实时数据）· `GET /api/path/diagnostic` + `POST /api/path/diagnostic/result`
- **节奏**：`GET /api/rhythm/today` · `POST /api/rhythm/{bedtime|morning}/done` · `POST /api/stories/generate`（顽固词故事串）
- **错题本**：`GET/POST /api/wrongs` · `POST /api/wrongs/photo`（OCR）· `parse|ocr|classify|batch|handboost` · `POST /api/wrongs/{id}/answer` · `DELETE /api/wrongs/{id}`
- **写作翻译**：`GET /api/wt/{templates|skills|upgrades|sentences}` + 详情
- **AI 讲解**：`POST /api/ai/explain/{word|grammar|wrong}`（DeepSeek，ADHD 友好，LRU 缓存 + 本地降级）· `POST /api/ai/essay/review`（作文批改）· `GET /api/ai/status`
- **倒计时**：`GET/POST /api/exam-countdown` · `DELETE /api/exam-countdown/{id}`

> 注：早期「美漫例句视频」功能（台词检索/视频截取）已于 2026-09 随版权与素材体积原因**永久下线**，相关 API/页面/数据已清理。

## 🗣️ 发音评分原理（真实音频特征）

1. edge-tts 合成参考音（按 `词+音色+语速` 缓存）
2. 录音与参考各提取 **13 维 MFCC**（丢弃能量维 c0）
3. 首尾静音 trim（消 TTS padding/环境噪音）
4. **DTW 对齐**（容忍语速差）+ 逐帧余弦相似度 → 0-100 分 + mic_level 1-5
冒烟实测：参考音自比 **100 分**，纯音对照 **53.6 分**。

## 📸 拍照识别（错题/自建题 OCR）

RapidOCR（PaddleOCR 系 onnxruntime 离线推理）→ 整页拆题：印刷体置信度实测 **0.986（98.6%）**；题目自动入库，阅读/完形文章自动作大题干。

## 🧪 测试（canonical）

```bash
cd backend
.venv/Scripts/python.exe -m unittest discover -s tests -p "test_*.py"
# 320+ tests OK（SM-2/FSRS · 调度 · 会话 · 发音 · 音素 · 语法/真题/自建题 · 教程 · OCR · 写作 · 路径 · 统计 UPSERT）
```

## 📁 结构

```
backend/
├── app/
│   ├── main.py            # FastAPI 入口（lifespan：env 加载 + 词库导入 + 服务装配）
│   ├── db.py              # SQLite 存储层（WAL + 锁 + 迁移 + 唯一索引 UPSERT）
│   ├── core/              # 纯逻辑：sm2/srs(FSRS)/scheduler/study/practice/speech/
│   │                      #   phonetics/tutorial/palace(节奏)/ocr/wrongbank/word_*/answer_parser...
│   ├── routers/           # 薄 HTTP 层：decks/study/speech/practice/exams/tutorials/wrongs/
│   │                      #   path(46→146)/palace/wt(写作)/ai/words/vocab_features/stats...
│   ├── data/              # 全部离线数据 JSON + 词库（真实可溯）
│   └── frontend/          # 多页面前端（app.js 底座 + 每页独立 js，静态资源禁缓存）
├── tests/                 # 单元 + API 测试（canonical）
├── scripts/               # 构建/修补脚本（词库/题库/教程构建可溯）
└── requirements.txt
```

## 🔑 AI 讲解配置（DeepSeek，可选）

```bash
cp backend/.env.example backend/.env   # 填 DEEPSEEK_API_KEY=sk-xxx
```
未配置时自动降级本地词库讲解（单词功能不中断）；`GET /api/ai/status` 可查状态。

## 📦 题库扩充方法（数据真实可溯）

- 语法题：52jingsai 文章存 GBK html → `scripts/build_grammar_bank.py` 登记重跑
- 真题：新东方列表页 html → `scripts/build_exam_bank.py`（支持 选X/【答案】/批量 ABCDE 等答案格式）
- 自建题（作业/试卷）：**前端上传文档即拆题**，无需写代码

## 工程要点（写给开发者）

- SQLite WAL + 单连接锁；新表 `CREATE TABLE IF NOT EXISTS` + 启动迁移自动补列
- **统计写入全部用单条 UPSERT**（唯一索引 idx_practice_stats_qd(qtype,date)/idx_speak_stats_date）——
  历史教训：曾用分号拼两条 SQL 单次 execute，Python 3.11 禁止多语句导致统计静默全丢 3 周（现已有回归测试）
- **写库/统计失败必须留痕**（logger.warning），禁止裸 `except: pass` 吞业务异常
- 自建题「有选项但未导入答案」的题无法判题 → 练习入口自动拦截/剔除并引导「答案导入」（前端套卷卡有「答案未导入」徽章）
- 测试用 `.venv/Scripts/python.exe`；TestClient 需 `__enter__` 触发 lifespan

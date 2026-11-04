# VocaFlash 项目大纲（给前端/后端开发者的地图）

> 专升本英语学习应用 + 美漫学习专区。后端 FastAPI + SQLite，前端纯静态 HTML（无构建工具），
> 例句全部来自真实美漫台词（转写自本地视频），可播放视频片段、AI 讲解。

## 1. 运行方式

| 项 | 说明 |
|---|---|
| 后端服务 | `cd backend && .venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8300` |
| 主页 | http://127.0.0.1:8300/test |
| 美漫学习专区 | http://127.0.0.1:8300/studio |
| 测试 | `cd backend && .venv/Scripts/python.exe -m unittest discover -s tests -p "test_*.py"`（124 个用例） |
| Python | 3.11.15，venv 由 uv 管理（`uv venv --allow-existing --python 3.11.15 .venv`） |
| 配置 | `backend/.env`（DEEPSEEK_API_KEY，AI 讲解用；缺失时自动降级本地讲解） |
| 一键启动 | `start.bat`（根目录） |

## 2. 目录结构

```
VocaFlash/
├── backend/                     # 全部后端 + 前端 + 数据
│   ├── app/                     # FastAPI 应用
│   │   ├── main.py              # 应用入口：路由注册、静态挂载、.env 加载
│   │   ├── db.py                # SQLite 存储层（词库/复习/会话/统计，单连接+锁）
│   │   ├── vocab.py             # 词库 JSON 定义（三档词汇路径常量）
│   │   ├── core/                # 业务服务层（无 HTTP，可单测）
│   │   │   ├── scheduler.py     # SM-2 复习调度（due/new 卡）
│   │   │   ├── study.py         # 学习会话（start_session/answer/结算）
│   │   │   ├── sm2.py           # SM-2 算法
│   │   │   ├── speech.py        # TTS（edge-tts）+ 发音评分（音素对齐）
│   │   │   ├── phonetics.py     # 音标→音素拆分
│   │   │   ├── practice.py      # 练习/考试模式（语法题、错题本上限）
│   │   │   ├── wrongbank.py     # 错题本
│   │   │   ├── tutorial.py      # 语法教程→卡片流引擎（section/example/text）
│   │   │   ├── cartoon.py       # 美漫台词库（检索/片段截取/单集台词）
│   │   │   ├── ai_tutor.py      # DeepSeek AI 讲解（单词/语法/错题/美漫台词）
│   │   │   ├── countdown.py     # 考试倒计时
│   │   │   └── ocr.py           # 错题拍照 OCR
│   │   ├── routers/             # HTTP API 层（薄壳：参数校验→调 core→返回）
│   │   │   ├── decks.py         # 词库列表/分页/搜索
│   │   │   ├── study.py         # 学习会话 API
│   │   │   ├── speech.py        # TTS/评分 API
│   │   │   ├── stats.py         # 统计 API
│   │   │   ├── progress.py      # 视频下载进度面板（递归扫描）
│   │   │   ├── cartoon.py       # 美漫台词检索/片段/单集台词/视频列表
│   │   │   ├── ai.py            # AI 讲解 API（/explain/word|grammar|wrong|line）
│   │   │   ├── tutorials.py     # 语法教程 API（卡片流）
│   │   │   ├── practice.py      # 练习/考试 API
│   │   │   ├── wrongs.py        # 错题本 API
│   │   │   ├── exams.py         # 考试 API
│   │   │   └── phonetics.py     # 音素 API
│   │   └── data/                # 数据文件
│   │       ├── vocab_zhongkao.json      # 中考词库 2395 词
│   │       ├── vocab_zhuanshengben.json # 专升本词库 3740 词
│   │       ├── vocab_cet4.json          # 四级词库 5187 词（共 11322 词）
│   │       ├── grammar_tutorials.json   # 语法教程（4 篇，含美漫原声例句段落）
│   │       ├── grammar_bank.json        # 语法练习题
│   │       ├── exam_bank.json           # 考试题
│   │       ├── cartoon_lines.db         # 美漫台词库（35万+ 条，含 FTS5 索引）
│   │       └── backup_vocab/            # 例句美漫化前备份
│   ├── cartoon_videos/          # 美漫视频（按动画分子目录，681 集计划）
│   │   ├── we_bare_bears/       # 咱们裸熊 146
│   │   ├── adventure_time/      # 探险活宝 272
│   │   ├── gravity_falls/       # 怪诞小镇 40
│   │   ├── star_vs_evil/        # 星蝶公主 75
│   │   └── Phineas and Ferb/    # 飞哥与小佛 129（Season 1-4 子目录）
│   ├── frontend/                # 纯静态前端（无构建，直接 FileResponse）
│   │   ├── test.html            # 主页（发音/会话/词库/教程/美漫专区入口）
│   │   ├── cartoon_studio.html  # 美漫学习专区（选动画→选集→视频+台词同步+点词讲解）
│   │   └── progress.html        # 下载/转写进度页
│   ├── scripts/                 # 数据构建/维护脚本（非服务代码）
│   │   ├── build_vocab.py       # 词库 JSON 构建
│   │   ├── build_grammar_bank.py / build_grammar_tutorials.py / build_exam_bank.py
│   │   ├── build_cartoon_bank.py # 视频→whisper 转写→台词库（--scan 增量，GPU/CPU 混合）
│   │   ├── replace_examples.py   # 词库例句美漫化（内存索引匹配+JSON/DB 同步）
│   │   ├── replace_tutorial_examples.py # 教程追加美漫原声例句
│   │   └── download_bears.py    # 西瓜卡通系下载器
│   └── tests/                   # 124 个 unittest（真实 DB + TestClient）
├── media_clips/                 # ffmpeg 截取的台词视频片段（clip API 缓存）
└── *.md                         # 项目文档
```

## 3. 数据流（核心理解）

```
词库 JSON ──import_all_levels──▶ SQLite words 表 ──/api/words──▶ 前端词库浏览
                                     │
美漫视频 ──whisper 转写──▶ cartoon_lines 表（35万+条，video_key+时间戳）
                                     │
例句美漫化 ──replace_examples.py──▶ words.example = 真实台词 + example_video 字段
                                     │
前端例句 ──▶ example_video ──▶ /api/cartoon/clip ──▶ ffmpeg 截片段 ──▶ 播放
                                     │
点"讲解" ──▶ /api/ai/explain/line ──▶ DeepSeek ──▶ 翻译+词义+口语亮点
```

## 4. 数据库表（backend/vocabflash.db + cartoon_lines.db）

| 库 | 表 | 说明 |
|---|---|---|
| vocabflash.db | decks / words / review_state / sessions / session_cards / session_answers / daily_stats / wrongs / practice_sessions / tutorial_progress | 词库+学习全流程；words 含 `example_video` 列（JSON：{key,start,end}） |
| cartoon_lines.db | cartoon_lines（show/season/episode/line/video_key/start_time/end_time）+ cartoon_fts（FTS5） | 美漫台词库；video_key 为**相对路径去后缀**（如 `we_bare_bears/we_bare_bears_S1E01`、`Phineas and Ferb/Season 1/S01E01-E02`），跨动画唯一 |

## 5. 美漫系统专题

- **转写**：`build_cartoon_bank.py --scan --workers N --gpu-workers M`（GPU 满载时 CPU 并行）；断点续传（video_key 已入库跳过）；低优先级（BelowNormal）
- **台词检索**：`/api/cartoon/search?q=`（FTS5）；**单集台词**：`/api/cartoon/episode?key=`；**片段**：`/api/cartoon/clip?key=&start=&end=`（ffmpeg 截取缓存）
- **视频流**：`/videos/{key}.mp4` 静态挂载（支持 Range 拖动）
- **例句美漫化**：replace_examples.py 内存倒排索引匹配（短句≤16词优先、有视频+100 加权、英美拼写归一化），JSON+DB 双写，原数据备份
- **美漫讲解**：`/api/ai/explain/line`（DeepSeek：翻译/词义/口语亮点，ADHD 友好，LRU 缓存，无 key 降级）

## 6. 前后端约定

- API 前缀 `/api`；JSON 交换；`?limit=&offset=` 分页惯例
- 前端纯静态：test.html/studio 直接 `fetch('/api/...')`，API 常量为空串（同源）
- 视频 key 含空格/斜杠 → 前端必须 `encodeURIComponent(key)`，后端 clip 输出文件名已安全化
- 深色蓝金主题（--accent:#eab308）；零 emoji 铁律；所有前端文件无构建、无依赖
- 新增页面：main.py 加 `@app.get("/xxx")` FileResponse + frontend/xxx.html

## 7. 测试约定

- `tests/` 下 `test_*.py`，跑全量 124 用例（canonical 命令见上）
- 用真实 DB（临时文件）+ TestClient，热路径优化不得破坏公开签名
- 新增功能至少补对应 test_*.py；修改 db 查询注意读不 commit（WAL 优化）

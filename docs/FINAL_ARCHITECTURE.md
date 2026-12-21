# FINAL_ARCHITECTURE

> 依据 2026-12-05 实际代码与运行库整理；不是设想架构。

## 一、技术栈

| 层 | 实际实现 |
|---|---|
| 后端 | Python 3.11 + FastAPI + Uvicorn，入口 `backend/app/main.py` |
| 数据 | SQLite（WAL），生产库 `backend/vocabflash.db`，39 张表 |
| 前端 | 原生 HTML/CSS/JS（无构建链），`backend/frontend/`，12 个页面 |
| 内容 | JSON 词库/真题/语法库：`backend/app/data/`（含 44 套真题、1173 道语法题、1451 组近义、1270 组词形） |
| AI | DeepSeek `deepseek-chat`（讲解、阅读解析草稿、翻译评分），未配置时降级本地 |
| 语音 | Edge TTS（`/api/speech/audio`），非固定音频源 |
| 测试 | pytest，40 个测试文件；本机全量约 500 项 |

## 二、模块关系

```
frontend (index/study/practice/ability/tutorials/essay/wrongs/history)
        │  fetch /api/*
        ▼
routers/  study · practice · ability · today · stats · words · wrongs · tutorials · translate · ai · speech
        │
        ▼
core/     study（会话/队列/FSRS 写入/结算）   ability（四维训练/延迟/阅读）
          practice（语法/真题）               reading_tutor（AI 解析草稿+证据核验）
          quota · plans · eligibility · level · selection_metrics · audit
          scheduler/srs/sm2 · palace（睡前/晨读） · wrongbank · synonyms · phrases
        │
        ▼
db.py (VocabDB：迁移、查询、聚合、台账)
        │
        ▼
SQLite vocabflash.db + app/data/*.json
```

## 三、关键数据流

1. **背单词**：开始会话 → 配额（plans/quota）→ 词池（回访/到期/补足/新词）→ 排序（风险档→频率→逾期→扰动）→ 会话卡（含 `selection_reason`）→ 答题 → FSRS 更新 + 掌握状态机 + 能力分账 + 结算台账。
2. **四维训练**：选词（薄弱优先→到期→已学）→ 生成题（基础/多义/词性/近义/词形/真题完形）→ 服务端按同一 seed 复算判分 → `ability_events` → `word_ability`。
3. **延迟验证**：首次学会 → 排 24H/7D/30D → 到期列表 → 用户自评 → `delayed_tests`（不改 FSRS）。
4. **阅读**：真题库 → 列表/正文（不含答案）→ 作答（服务端判分，计入 context）→ 错因（人工选择，白名单）→ AI 解析草稿（证据必须能在原文找到）。
5. **练习**：语法库/真题库 → 小节作答 → 错题本；题库完整性由 `test_practice_bank.py` 守门。
6. **今日中心**：`/api/today/plan` 只读聚合新词/复习/延迟/薄弱/阅读/错题，不写记录。

## 四、明确不共享的状态

- FSRS 排程（`review_state`）只由正式复习写入；四维训练、延迟测试、阅读均不改 FSRS。
- 能力事件（`ability_events`）与错题本（`wrong_questions`）独立，不互相冒充。
- 会话结算以 `daily_settlements` 增量入账，避免重复累计。

## 五、部署形态

单机个人应用：`start_hidden.vbs` 启动 Uvicorn（127.0.0.1:8301），SQLite 本地文件；无多用户鉴权（本机单用户）。不是公网多租户服务。

# VocaFlash 每周测评（2026-12）

## 周期与时区
- 周一 00:00 至周日 23:59:59 为一个测评周；时区 `VOCAFLASH_TZ`，默认 `Asia/Shanghai`。
- 每周日开放本周测评；周一至周六不开放新测评。
- 上周测评未完成且上周存在合格词汇 → 进入 overdue 锁定：正常学习 API 返回 `423`，只在完成补测后解锁；分数不影响解锁。
- 上周无合格词汇 → 自动生成空 completed 周期，不锁定。
- 允许访问：`/api/weekly/*`、`/api/health`、`/api/stats/*`、测评页面；被锁：`/api/sessions`、`/api/study`、`/api/practice`、`/api/today`、`/api/palace`、`/api/translate`。

## 资格（确定性）
`session_answers` 中同时满足：
1. `is_formal=1` 且 `event_type IN ('first_learn','formal_review','legacy')`；
2. `answered_at`（缺失回退 `study_sessions.started_at`）在本周 `week_start..week_end`；
3. 按 `word_id` 取本周时间/ID 最后一条有效作答；
4. 最后一条 `quality ∈ {1,2,3,4}`（1 Completely Forgotten、2 Difficult、3 Some Difficulty、4 Normal Recall）；`quality=5 Easy` 排除。

同一词多次事件只算 1 个不同词；只查看/收藏/extra_practice/spelling 不进入；上周词不进入。
排序：质量 1→4 优先，同质量按 `sha256(week_start:word_id)` 确定性散列；不随机改变总数。

## 题量与结构
- Section A 词汇输入：N = 合格词数；中文释义→输入英文单词；每题 60 秒。
- Section B 翻译：5 英译中 + 5 中译英，只用本周合格词池；无时限；N 不足 5 时按确定性循环复用合格词，不引入不合格词。
- 题目顺序、词池、判分元数据写入不可变快照 `weekly_assessments.snapshot_json`；刷新/重新登录/学习记录变化不重建。

## 服务端计时
- `weekly_questions.started_ts/deadline_ts` 由服务器时间写入；每题只有成为当前活动题才开始计时。
- 超时：提交迟到答案/打开页面发现过期 → 标 `timeout`、0 分；下一题从上一题截止时间开始计时（离开页面不能白赚时间）。
- 答案必须按当前活动题提交；重复提交同一题返回 `duplicate`，不重复计分。
- 翻译题 `deadline_ts=NULL`，不显示/不执行倒计时。

## 判分
- 词汇：英文 canonical word 去首尾/归一空白、大小写不敏感完全一致。
- 英译中：解析 `words.meaning` 多义项（去 POS 前缀/括号，按分号/逗号/斜杠切分，生成去“的/地/得”变体），中文去标点/空白并可选繁转简（若安装 zhconv）；答案等于词项或包含长度≥2完整词项即正确。
- 中译英：英文 canonical word 大小写不敏感完全一致；不接受无语义证据的模糊匹配。
- 不使用付费 AI 判分。

## 提交与报告
- 所有题已答/超时后 `POST /api/weekly/assessment/{id}/submit` 幂等提交；未完成题拒绝提交。
- 报告持久化 `report_json`：总分、总题数、对错/超时、词汇/英译中/中译英正确率、拼写错误、词义混淆、薄弱词与优先级（P0/P1/P2）、推荐复习词。
- 不改 FSRS、不写掌握状态；正确一次不会自动标记已掌握。

## API
- `GET /api/weekly/status`
- `POST /api/weekly/start`
- `GET /api/weekly/assessment/{id}`
- `POST /api/weekly/assessment/{id}/answer` `{question_id, response}`
- `POST /api/weekly/assessment/{id}/submit`
- `GET /api/weekly/history`

## 迁移与回滚
- 新增表 `weekly_assessments`、`weekly_questions` 及索引；不改既有表字段；可回滚删除新表（不影响既有学习记录）。
- 服务重启后从数据库恢复测评/截止时间；前端页面每 250ms 仅按服务端返回的 `deadline_ts` 与 `server_now` 显示倒计时。

## 测试
`pytest tests/test_weekly.py -q`：资格/动态题量/快照/计时/迟到/重复作答/提交/报告/锁定/空周期/翻译判分/API 锁定。

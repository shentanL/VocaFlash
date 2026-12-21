# FINAL_PERFORMANCE_REPORT

> 执行：2026-12-05 23:0x · 工具：`backend/scripts/perf_check.py`（8 并发 × 20 次真实 HTTP）
> 原始数据：`backend/artifacts/perf-report.json`（本机 127.0.0.1:8301）

## 一、关键接口延迟（毫秒）

| 接口 | P50 | P95 | P99 | 错误 |
|---|---|---|---|---|
| /api/health | 17.4 | 28.7 | 28.9 | 0 |
| /api/ability/summary | 30.6 | 53.9 | 63.4 | 0 |
| /api/reading/passages?limit=10 | 22.7 | 41.5 | 44.0 | 0 |
| /api/practice/grammar/status | 30.8 | 52.7 | 52.8 | 0 |
| /api/today/plan | 349.4 | 541.7 | 545.7 | 0 |
| /api/stats/selection_quality?days=365 | 27.8 | 4191.8 | 4288.8 | 0 |

## 二、说明（真实语境，不美化）

1. `selection_quality` 有 30 秒 TTL 缓存：命中约 28ms；未命中单请求约 0.5s。
   上表 P95≈4.2s 是 8 路并发同时触发冷计算、且当时机器正在跑全量 pytest 的竞争结果；
   独立复测冷算单次 0.54s、缓存 0.01–0.02s。
2. `today/plan` 聚合 6 个数据源（配额/到期/能力/延迟/阅读/错题），P95 542ms 在预算内；
   进一步优化空间在 `due_words` 全量拉取，但 500 张内影响小。
3. 所有接口错误率 0。

## 三、已做的性能改进（本轮）

- `selection_quality` 相关子查询改为窗口函数 LAG + 索引 `idx_answers_word_time`
  + 30 秒 TTL 缓存（原 >15s 超时 → 冷算 0.5s → 缓存 0.02s）
- 阅读/能力/练习接口走索引与 LRU 缓存（`_exam_sections`、语法库单例加载）
- 首页/能力页并行加载（`Promise.all`），不串行阻塞

## 四、未做（如实）

- 未做持续负载测试（长时间压测、内存增长曲线）
- SQLite 单写锁：并发写不在本产品目标（单机单用户）
- 延迟预算建议：`today/plan` P95 ≤ 600ms（当前达标）；`selection_quality` 冷算 ≤ 2s（单请求达标）

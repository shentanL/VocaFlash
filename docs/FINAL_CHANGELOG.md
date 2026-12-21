# FINAL_CHANGELOG

## 2026-12-05 · Ultimate 改造（本日）

最终验证：**524 passed / 2 skipped**；审计 error=0；E2E 17/17；备份恢复 identical=true；安全 PASS。

### 新增能力

- 四维训练扩展：一词多义、词性判断、近义辨析、词形变化、真题完形（全部来自真实数据）
- 能力分账接入背单词答题：复习→词义识别、门禁首答→主动提取、拼写训练→拼写+提取
- 延迟验证 24H/7D/30D：自动排期、到期才测、未测不计分母
- 阅读：真人错因标签（9 类）+ AI 解析草稿（原文证据核验，状态 ai_draft/ai_unverified）
- 今日学习中心：`/api/today/plan` + 能力页卡片（新词/复习/延迟/薄弱/阅读/错题，必做与可选分开）
- 薄弱词回灌：能力弱词优先进入专项训练（attempts≥2、正确率<60%）

### 内容修复

- 语法题库 1,071 → 1,173（合并 111 道教程题、删除 9 道完全重复）
- 真题：补 6 道缺失答案、2 道残缺选项、拆分 OCR 挤压选项、清噪声；1 道无法恢复如实禁用
- 修复 2023 吉林词汇整节不可练

### 工程

- CI workflow（compileall + 密钥扫描 + 题库校验 + 测试；未在 GitHub 实跑）
- 性能脚本 `perf_check.py`（P50/P95/P99）、E2E 冒烟 `e2e_smoke.py`、备份恢复校验 `backup_restore_check.py`
- 安全扫描 `security_check.py`（PASS）
- 并发/幂等测试：并发写 200 条不丢、重复答题被拒
- `selection_quality` 窗口函数 + 索引 + 30 秒 TTL 缓存（首算 0.5s，缓存 ~0.02s）

### 文档

- FINAL_ARCHITECTURE / FEATURE_MATRIX / LEARNING_ENGINE_SPEC / ALGORITHM_SPEC /
  API_SPEC / DATA_DICTIONARY / TEST_REPORT / PERFORMANCE_REPORT / SECURITY_REPORT /
  BACKUP_RESTORE_REPORT / DEPLOYMENT_GUIDE / KNOWN_LIMITATIONS / CHANGELOG / RELEASE_CHECKLIST

## 2026-12-05 · V3 能力模型

- 四维分账、能力面板 `/ability`、延迟验证、103 篇真题阅读迁移
- 修复 delayed_tests 未 commit 的丢数据 bug
- 回填 259 词 / 777 条延迟测试

## 2026-12-05 · V2.1 抽词引擎

- 统一配额、风险分档排序、三字母数据驱动准入、回访平衡、可解释性（`selection_reason`/`/why`）
- 结算台账 + 数据审计（A1–A4）

## 2026-12-01 · 数据可信化

- 修复 26 天机械复制 `daily_stats`、重复结算；新增 `daily_settlements`
- 生词本阈值修正（quality≤3）

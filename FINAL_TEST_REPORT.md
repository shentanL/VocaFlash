# FINAL_TEST_REPORT

> 最终执行：2026-12-05 23:17 · 命令：`pytest tests/ -q --tb=short -p no:cacheprovider`（backend/.venv）
> 结果：**524 passed / 2 skipped**，耗时 221.8s，0 failed。

## 一、覆盖范围

| 类别 | 测试文件（40 个） |
|---|---|
| 学习核心 | test_study / test_v3_mastery / test_v3_recall / test_v21_engine / test_plans / test_level |
| 抽词与配额 | test_eligibility / test_v21_engine / test_concurrency |
| 能力 V3 | test_v3_ability / test_ability_modes / test_reading_tutor |
| 数据可信 | test_v3_audit / test_v3_stats_truth / test_upgrade_p01 |
| 练习与题库 | test_practice / test_practice_bank / test_phrases / test_synonyms / test_translate |
| 页面/接口 | test_api / test_ocr_wrongs / test_speech / test_wt 等 |

## 二、本轮新增测试

| 套件 | 数量 | 锁定的行为 |
|---|---|---|
| `test_ability_modes.py` | 8 | 多义/词性/近义/词形/完形生成与判分；训练不改 FSRS；薄弱词优先；**薄弱词进每日队列且作答不改 FSRS 到期日** |
| `test_reading_tutor.py` | 5 | 证据核验；AI 草稿标记；无证据降级；未配置 Key 报错；错因白名单 |
| `test_concurrency.py` | 2 | 8 线程 × 200 次写入不丢；重复答题被拒且只落 1 条 |
| `test_practice_bank.py` | 6 | 题库完整性四不变量 + 池化作答只发可判题 |
| `test_upgrade_p01.py`（修正） | 2 | 吉林卷补齐后可练；合成「有选项无答案」节必须拒练 |

## 三、历史失败与修复（本日）

| 失败 | 根因 | 修复 |
|---|---|---|
| `test_no_answer_jilin_section_marked` / `test_start_exam_rejects_no_answer_section` | 断言「吉林卷必须不可练」，与题库补齐后的事实冲突 | 改为断言「已可练」+「合成无答案节必须拒练」 |
| 526 轮中 `test_warmup_never_displaces_urgent` 等 | 旧断言与 V2.1 排序实现不符 | 已按实现修正（早前完成） |

## 四、跳过项（2）

- 现有历史 skip（与既有测试的标记一致，非本轮引入）；详见 pytest 输出。

## 五、配套验证（同日实测）

| 项 | 结果 |
|---|---|
| 数据审计 `scripts/audit_data.py` | **error=0 warn=0** |
| E2E 冒烟 `scripts/e2e_smoke.py` | **17/17 通过**（8 页面 + 9 API） |
| 备份恢复 `scripts/backup_restore_check.py` | integrity **ok**，源=备份=恢复 **identical=true** |
| 安全 `scripts/security_check.py` | **PASS**（0 密钥命中、0 敏感文件入库） |
| 依赖漏洞 `pip-audit` | **No known vulnerabilities found** |
| 题库校验 `repair_practice_bank.py --check` | 语法 1173 题 bad=0；真题 44 套 bad=0 |
| 响应式 | 4 页 × 6 宽度（320–1280）无横向溢出（真实浏览器） |
| 四主题 | 能力页 4 主题无溢出（真实浏览器） |

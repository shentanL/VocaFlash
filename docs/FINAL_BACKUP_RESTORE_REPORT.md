# FINAL_BACKUP_RESTORE_REPORT

> 执行：2026-12-05 23:13（重跑） · 脚本：`backend/scripts/backup_restore_check.py`
> 原始结果：`backend/artifacts/backup-restore-report.json`

## 一、流程（真实执行）

1. SQLite backup API 把生产库复制到 `artifacts/backups/vocabflash-20261205-*.db`
2. 对备份执行 `PRAGMA integrity_check`
3. 统计 8 张关键表行数
4. 把备份再恢复到临时路径，逐表比对
5. 输出 JSON；不一致则脚本退出码 1

## 二、结果

| 项 | 结果 |
|---|---|
| integrity_check | **ok** |
| 源库 = 备份 = 恢复副本 | **true** |
| 备份大小 | 见 `backup-restore-report.json`（约 11.7 MB） |

逐表行数（源库）：

| 表 | 行数 |
|---|---|
| words | 11,809 |
| review_state | 3,677 |
| session_answers | 10,966 |
| study_sessions | 489 |
| ability_events | 13 |
| delayed_tests | 777 |
| daily_stats | 101 |
| wrong_questions | 1 |

## 三、恢复方式

```bat
stop.bat
copy backend\artifacts\backups\vocabflash-<时间>.db backend\vocabflash.db
start_hidden.vbs
```

恢复后跑 `python scripts/audit_data.py`（应 error=0）与 `python scripts/e2e_smoke.py`（17/17）。

## 四、边界

- 备份是手动脚本，不是自动定时任务。
- 备份文件与生产库同盘；磁盘损坏场景需要用户另存异地。
- 未验证「部分表恢复到旧版本」的降级迁移（只验证整库恢复）。

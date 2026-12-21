# VocaFlash 部署与更新说明（2026-12-05）

## 一、运行方式

| 操作 | 命令/文件 |
|---|---|
| 启动（隐藏窗口 + 自动打开浏览器） | 双击 `start_hidden.vbs` 或 `cscript //nologo start_hidden.vbs` |
| 启动（可见窗口） | 双击 `start.bat` |
| 停止 | 双击 `stop.bat` |
| 地址 | http://127.0.0.1:8301/ |
| 服务进程 | `backend\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8301` |

`start*.bat/vbs` 会先杀掉占用 8301 的旧进程再启动，保证加载最新代码。

## 二、本次更新内容（V2.1 + V3）

- 抽词引擎 V2.1：统一配额、风险分档排序、三字母数据驱动准入、回访平衡、抽词可观测性
- V3 能力模型：四维分账 / 24H-7D-30D 延迟验证 / 真题阅读迁移 / `/ability` 页面
- 数据修复：结算台账、逐卡重算、生词本阈值、审计脚本

## 三、部署步骤（已执行）

1. 静态资源版本号统一推进到 `?v=20261205a1`（10 个 HTML，强制浏览器拉新 JS/CSS）
2. 停止旧进程（8301）
3. `cscript //nologo start_hidden.vbs` 启动新进程
4. 冒烟验证（全部通过）：
   - `GET /api/health` → 200
   - `GET /ability` → 200
   - `GET /api/ability/summary` → 200
   - `GET /api/stats/selection_quality?days=365` → 200，**0.5s**（优化前 >15s 超时）
   - `GET /api/reading/passages?limit=2` → 200
5. 浏览器实测：导航出现「能力」，能力页显示真实分数（词义识别 2/2、语境理解 0%）

## 四、数据库变更（自动迁移，向后兼容）

启动时自动执行守卫式创建/补列，无需手工操作：

- `ability_events` / `word_ability` / `delayed_tests`（新表）
- `session_cards.reason`、`study_sessions.rule_version`
- `daily_stats.source`、`daily_settlements`
- `session_answers` 客观行为 4 列、`review_state.mastery_state/mastery_src`
- 索引 `idx_answers_word_time`（保持率查询提速）

## 五、回滚

1. 代码回滚到上一个提交即可（新增列/表有默认值，旧代码可忽略）
2. 数据回滚点：`backend/vocabflash.db.bak-20261203-151529`
3. 若只想停服务：`stop.bat`

## 六、验收命令

```bash
cd backend
./.venv/Scripts/python.exe -m pytest tests/ -q        # 全量回归
./.venv/Scripts/python.exe scripts/audit_data.py      # 数据完整性审计
./.venv/Scripts/python.exe scripts/simulate_v21_scenarios.py   # 12 场景对照
```

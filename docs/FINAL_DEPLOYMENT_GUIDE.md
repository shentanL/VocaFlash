# FINAL_DEPLOYMENT_GUIDE

## 一、环境要求

- Windows 10/11，Python 3.11（项目自带 `backend/.venv`）
- 端口 8301（本机回环，不对公网开放）
- 可选：DeepSeek API Key（AI 讲解/阅读解析；不配置则相关功能降级）

## 二、首次安装

```bat
cd backend
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
copy .env.example .env    （若存在；填 DEEPSEEK_API_KEY）
```

数据库无需手工建：启动时自动迁移（守卫式 `CREATE TABLE IF NOT EXISTS` / 幂等 `ALTER TABLE`）。

## 三、启动 / 停止

| 操作 | 命令 |
|---|---|
| 启动（隐藏窗口 + 自动打开浏览器） | `cscript //nologo start_hidden.vbs` |
| 启动（可见） | `start.bat` |
| 停止 | `stop.bat` |
| 手动 | `backend\.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8301` |

`start_hidden.vbs` 会先结束占用 8301 的旧进程，保证加载新代码。

## 四、升级

1. 备份数据库（见第五节）。
2. 覆盖代码（保留 `backend/vocabflash.db`、`.env`）。
3. 静态资源版本号推进（`?v=YYYYMMDDx`），避免浏览器缓存旧 JS。
4. 重启服务。
5. 冒烟：`python scripts/e2e_smoke.py`（17 项全 200）+ 打开首页/能力页。

## 五、备份与恢复（已实测）

```bat
cd backend
.venv\Scripts\python scripts\backup_restore_check.py
```

- 备份写入 `backend/artifacts/backups/vocabflash-<时间>.db`
- 脚本会 `integrity_check`、逐表比对「源=备份=恢复副本」，输出 `artifacts/backup-restore-report.json`
- 手工恢复：停止服务 → 用备份文件覆盖 `backend/vocabflash.db`（先保留故障库）→ 启动

## 六、健康检查

| 项 | 命令/地址 |
|---|---|
| 健康 | `GET /api/health` → 200 |
| 今日中心 | `GET /api/today/plan` |
| 能力 | `GET /api/ability/summary` |
| 数据审计 | `python scripts/audit_data.py` → error=0 |
| 题库完整性 | `python scripts/repair_practice_bank.py --check` |

## 七、回滚

1. 停服务；2. 代码回退到上一版本；3. 如迁移不兼容，用备份库覆盖；4. 启动并跑冒烟。
新增表/列均有默认值，旧代码可忽略未知列；仅当旧代码报错时才需要库回滚。

## 八、安全

- `.env`、数据库、日志不进仓库；`scripts/security_check.py` 扫描密钥与敏感文件。
- 服务只监听 127.0.0.1；无公网暴露、无多用户鉴权（单机个人应用）。
- 不在日志/接口返回 API Key。

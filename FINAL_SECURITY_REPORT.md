# FINAL_SECURITY_REPORT

> 执行时间：2026-12-05 · 工具：`backend/scripts/security_check.py` · 结果文件：`backend/artifacts/security-report.json`

## 一、结果

| 项 | 结果 |
|---|---|
| 密钥扫描（backend 全量 .py/.js/.json/.md/.html/.css/.yml/.bat/.vbs） | **0 命中** |
| 明文 DeepSeek Key / 密码 / secret 模式 | **0 命中** |
| Git 跟踪敏感文件（.env/.session/.log/生产库） | **0 个** |
| 总判定 | **PASS** |

## 二、覆盖范围与边界

- 扫描目录：`VocaFlash/backend`（代码、数据、前端、脚本、文档）。
- 跳过：`.venv`、`node_modules`、`__pycache__`、`artifacts`、备份目录（二进制/缓存）。
- 已确认 `.env` 未进 git；数据库文件未进 git。
- 服务仅监听 `127.0.0.1`，无公网暴露；单机单用户，无多用户鉴权（设计如此）。
- 第三方依赖漏洞扫描：`pip-audit -r requirements.txt` → **No known vulnerabilities found**（2026-12-05 执行）。

## 三、代码层安全约束（实现事实）

- AI Key 只从环境变量/`.env` 读取，不写入代码、不返回前端。
- 四维训练判分在服务端复算，前端拿不到答案（`_expected` 在返回前剥离，测试锁定）。
- 重复答题被服务端拒绝（`test_concurrency.py`）。
- 阅读解析接口对 AI 输出做证据核验，缺证据降级 `ai_unverified`，不冒充官方解析。

## 四、建议（未做）

1. 把 `pip-audit` 加进 CI（本机已跑过，结果为无已知漏洞）。
2. 若未来开放局域网/公网，必须加鉴权、CSRF/限流与 HTTPS。
3. 定期轮换 DeepSeek Key；日志侧继续避免打印请求头。

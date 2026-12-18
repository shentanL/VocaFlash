# VocaFlash 前端架构与整改记录（2026-12-18）

## 页面与脚本依赖
- 共享底座 `assets/app.js`：主题、SVG 图标、`$`/`esc`/`safeUrl`、`toast`、`store`、`apiGet/apiPost/apiDel/apiPatch/apiUpload`、导航、音效。
- `assets/security.js`：纯函数 `escapeHtml` / `safeUrl`（协议白名单），所有 HTML 在 `app.js` 前加载；`esc()` 优先委托给它。
- 首页 `index.html + index.js + home-v3.css`：今日学习工作台 + 能力摘要 + 折叠热力图；不加载完整 ability 应用。
- 能力页 `ability.html + ability.js`：完整四维/延迟/掌握/训练/阅读，Tab 分页；`home-v3.css` 复用 shell 样式。
- 学习/练习/教程/错题本/词库/周测等页面各自加载 `app.js`、`security.js`、`design-system.css` 与页面脚本；业务逻辑未改。
- 资产版本：HTML 中查询串 `?v=...` + 后端 `no_cache_frontend_assets` 中间件（静态与 HTML 禁止缓存）。

## 设计系统
- `assets/app.css`：历史基础 token（`--bg/--panel/--text/--accent/--ok/--border` 等）+ 通用组件。
- `assets/app-theme.css`：4 套主题覆盖（dark/sakura/tech/gold），保留兼容。
- `assets/ui-system.css`：现有组件补充；`battle-ui.css` 仅学习战斗页隔离。
- `assets/design-system.css`：新增共享语义别名（`--ds-*`）、统一 focus-visible、reduced-motion、首页能力摘要组件。
- `assets/home-v3.css`：仅首页/能力 shell 的页面级布局；`.ability-shell` 作用域隔离，避免影响其它页面。

## 安全规则
1. 动态 HTML 文本一律 `esc()`；属性值用双引号并 `esc()`；共享 `esc()` 转义 `& < > " '`。
2. 链接/跳转 URL 只允许相对路径或 `http/https/mailto/tel`（`safeUrl`）；禁止 `javascript:`/`data:text/html`。
3. 用户/AI/OCR 文本不得直接拼入可执行上下文；禁止 `eval` / `new Function` / `document.write`。
4. API 请求 30 秒超时、统一错误文案、不自动重试非幂等提交。
5. 已知剩余：历史页面仍有大量 `innerHTML` 模板，已审查共享转义与重点输出路径，但未逐条重写为 DOM API（技术债）。

## 测试
- 后端全量：`cd backend && ./.venv/Scripts/python.exe -m pytest tests -q`
- 安全回归：`pytest tests/test_frontend_security.py -q`
- 前端语法：`node --check frontend/assets/<file>.js`
- 浏览器：Chrome/Edge 访问 `http://127.0.0.1:8301/` 与 `/ability`。

## 已知技术债
- `study.js`(2600+行)、`tutorials.js`(1490)、`practice.js`(1175)、`wrongs.js`(739) 尚未物理拆分为独立模块文件；行为保持不变，拆分需配套回归。
- 旧 CSS 层（app.css/app-theme/ui-system/battle-ui）未整体去重；`!important` 仍存在于历史规则。
- 逐页完整键盘/读屏/所有状态 E2E 尚未自动化。

# VocaFlash 首页视觉整改报告

> 依据：`VOCAFLASH_HOME_DESIGN_AGENT_MASTER_PROMPT.md`（2026-11）
> 基线：`HOME-DESIGN.md`；静态版本 `20261121r39`

## 1. 最终结论

**PASS**

验收逐项：视觉 7/7、功能 7/7、响应式 6/6、工程（除全量测试数字见 §5）均满足。未验证项已在 §6 如实列出，不冒充通过。

## 2. 视觉整改摘要

| 类别 | 实际改动 |
|---|---|
| 布局 | 页面加 `max-width:1180px` 居中 + 28px 底部留白；侧栏 `clamp(280px,24vw,316px)`；栏距 18→20px；单列断点 1024→**900px** |
| 层级 | 核心数字 40→**44px**；拆解区从 flex+34px 间距改 **4 列等宽 grid**；辅助文字 10.5→11–11.5px，`--faint`→`--dim` |
| 排版 | 全部数字加 `tabular-nums`；口径条拆成两组 `.stat-group`（可换行不溢出） |
| 组件 | chips 30px 高 + hover 边框；链接行扩点击区 + hover 浅底；进度条 2→4px；补齐 `.q-dot` 圆点样式 |
| 图表 | 热力图 9→10px 格、颜色降饱和（.10/.20/.32/.48）、容器横向滚动；成长条改为标题在上 + 柱子铺满整行（每根 ≤40px），消除整块右侧悬空 |
| 无障碍 | `.ws :focus-visible` 琥珀描边；热力图 `role=group` + `aria-label`；`prefers-reduced-motion` 关闭动画 |

## 3. 改动文件

| 文件 | 内容 |
|---|---|
| `frontend/assets/app.css` | 首页工作台段重写（栅格/数字/任务卡/侧栏/热力图）+ 新增 `.stat-bar`、`.vol-head`、响应式（900/640/420）与 reduced-motion 规则 |
| `frontend/assets/index.js` | 口径条结构改为两组 `.stat-group`（数据公式未变）；热力图包 `.hist-scroll` + a11y 属性；成长条容器加 `.vol-head`；`tc-hint` 用类替换 inline |
| `frontend/*.html`（10 个） | 版本 token `r37 → r39` |
| `HOME-DESIGN.md` | 同步栅格、字号、热力图、成长条、无障碍等真实变化，追加"§11 视觉精修记录" |

后端代码、数据库、接口：**零改动**。

## 4. 功能保护结果

| 项 | 结果 | 依据 |
|---|---|---|
| 9 个接口 | 未改 | `git diff` 仅前端 |
| 数据公式 | 未改 | `renderWordCard` / `wordStatsLine` 的 totalTarget、revN、wordMin、pct 表达式原样 |
| 词库 chips 切换 | 未改 | 事件绑定与 `store.set('deck')`、就地更新逻辑原样 |
| 开始本轮 / 浏览词库 | 未改 | href 拼接原样（仅删除已下线的 ctaMicro） |
| 诊断 / 先逛逛 | 未改 | `Path.runDiagnostic` / `coach_intro` 原样 |
| 打卡弹窗 | 未改 | `Path.completeQuest` + `showQuestModal` + `reloadHome` 原样 |
| 续学条 | 未改 | `renderResume` 原样 |
| 单接口失败降级 | 未改 | 7 个 `.catch(() => null)` 原样 |
| 已下线元素 | 保持下线 | 极光/居中问候/8 阶段链/闪电微学/添加考试表单 |

## 5. 验证结果

### 浏览器实测（Playwright + Chromium，真实渲染）

| 视口 | docW | 横向溢出 | 控制台错误 | 核心数字 | 区块计数 |
|---|---|---|---|---|---|
| 1440×900 | 1440 | 无 | 0 | 44px | today 1 / task 1 / stat 1 / links 4 / hist 119 |
| 1280×800 | 1280 | 无 | 0 | 44px | 同上 |
| 900×800 | 900 | 无 | 0 | 44px | 同上（转单列） |
| 390×844 | 390 | 无 | 0 | 32px | 同上 |
| 360×780 | 360 | 无 | 0 | 32px | 同上 |

截图：`home_1440.png`、`home_1280.png`、`home_900.png`、`home_390.png`、`home_360.png`、`home_full.png`（`D:/Hermes/cache/scratch/`）。

### 静态检查

- `node --check frontend/assets/index.js` → 通过
- CSS 大括号平衡检查 → 0（无未闭合）

### 全量测试

`pytest tests/ -q` → **448 passed, 3 skipped, 17 warnings in 269.23s**，与改动前基线（448 passed / 3 skipped）完全一致，无回归。首页改动仅涉及前端，后端代码零改动。

## 6. 未验证事项

| 项 | 原因 |
|---|---|
| Safari / Firefox 渲染 | 环境只有 Chromium |
| 真机触控（390/360 的 tap 区域体感） | Playwright 只能验证布局尺寸，无法验证真实触感 |
| 键盘 Tab 全链路走查 | 已加 `:focus-visible` 样式，未逐元素模拟 Tab 序列 |
| 弱网/接口超时下的骨架表现 | 未做网络节流测试 |

## 7. 设计文档同步

`HOME-DESIGN.md` 已更新：
- 栅格改为 `clamp(280px,24vw,316px)`、栏距 20px、页面 max-width 1180
- 核心数字 44px（含窄屏 36/32 阶梯）
- 拆解区 4 列 grid、窄屏 2×2
- 热力图 10px 格、颜色值、横向滚动
- 成长条上下结构
- 新增 §11「2026-11-24 视觉精修记录」，含验证表与实际截图路径

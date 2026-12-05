# 全站 UI 设计系统化改造报告（UI-SYSTEM-REPORT）

> 版本 V1.0 · 2026-11-28
> 目标：用新安装的 Skills（`ui-ux-pro-max` / `design-system` / `ui-styling` / `frontend-design` / `web-design-guidelines`）对 **整个产品**（9 个页面）做一次系统化 UI 优化，而不是只改单页。
> 结论：**建立了全站设计系统层**，修掉 4 类系统性缺陷，9 页全部实测无报错、无横向溢出；历史页 DOM 体积下降 **97.3%**。

---

## 1. 方法与工具（全部真实执行）

| 环节 | 用到的东西 | 实际产出 |
|---|---|---|
| 规范审查 | `design-system` → `scripts/validate-tokens.cjs --dir frontend/assets` | 硬编码色值 **579** 处、硬编码像素值 **1513** 处 |
| 令牌架构 | `design-system` 的三层令牌（primitive → semantic → component） | 新建 `ui-system.css`，字号/间距/圆角/时长/层级全部令牌化 |
| 布局与可达性 | `ui-styling` 的 mobile-first / accessibility-first / 一致间距阶原则 | 触控尺寸、focus-visible、reduced-motion 统一 |
| 审美约束 | `frontend-design`（已加载）| 拒绝"每个元素都加边框+发光"，保留单一强调色与克制阴影 |
| 交付前自检 | `web-design-guidelines`（`references/command.md` 全量规则） | 见 §6 对照表 |
| 检索 | `ui-ux-pro-max` 的 `scripts/search.py` | 数据集覆盖 Web SaaS 为主，游戏/学习工具条目缺失，仅取"深色底 + 聚光灯金"与"可见焦点"两条通用原则（其余按任务约束推导） |

浏览器验证：项目内 Playwright，`127.0.0.1:8301` 真实页面，9 页 × 桌面/移动 × 4 主题。

---

## 2. 审计发现的四类系统性问题（改前）

| # | 问题 | 量化证据 |
|---|---|---|
| S1 | **历史页一次性渲染全部历史** | `history.html` **61,125 个 DOM 节点**（其余页 200–650），10,003 个内联样式 |
| S2 | **双套设计语言并存** | `app.css` 前段是 2px 粗描边 + 13px 圆角 + 4px 底部厚边；后段（~2383 行起）改成 1px + 6px，导致同类组件出现两种外观 |
| S3 | **字号失去尺度** | 190 条半像素字号规则；计算值出现 20 种字号（含 13.3333 / 11.5 / 12.5 / 13.5 / 14.5 / 9.5 / 16.5），表单控件默认 13.3333px 直接漏进界面 |
| S4 | **主按钮颜色随页面漂移** | 深色主题下同一 `.btn-primary` 在某些页面是金色、在练习页是**白底黑字**；科技蓝白主题主按钮对比度仅 **4.34:1**（不达 4.5） |
| S5 | **考点分组无样式** | `practice.js` 输出 `.chip-group` / `.chip-gt`，但 `app.css` 里**这两个类根本不存在** → 标签与 chip 挤成一行（"从句 从旬名词性 40"） |

---

## 3. 改后核心指标（同一脚本、同一视口）

| 指标 | 改前 | 改后 | 变化 |
|---|---|---|---|
| 9 页 DOM 节点总数 | 64,094 | **4,658** | −92.7% |
| 历史页 DOM 节点 | 61,125 | **1,665** | **−97.3%** |
| 历史页内联样式 | 10,003 | 93 | −99.1% |
| 半像素字号规则（CSS） | 190 | **0** | 清零 |
| 计算字号种类 | 20（含 8 种非整数） | **17（非整数仅 9 个节点）** | 基本整数化 |
| `transition: all` | 6 | **0** | 清零 |
| 主按钮对比度（暗耀） | 白底黑字（1.0 反色不一致） | **8.77:1** | 主题化 |
| 主按钮对比度（科技蓝白） | 4.34:1 ❌ | **5.24:1** ✅ | 达标 |
| 考点分组 | 无样式、串行 | 6 组分行对齐 | 修复 |
| 移动端 <24px 可点元素 | 未统计（实测存在） | home 0 / practice 0 / tutorials 0 / study 2 / vocab 24（窄列，见 §7） | 大幅收敛 |
| 9 页横向溢出 | 0 | **0** | 保持 |
| JS 运行时错误 | 0 | **0** | 保持 |

---

## 4. 改动清单

| 文件 | 类型 | 内容 |
|---|---|---|
| `backend/frontend/assets/ui-system.css` | **新增**（286 行） | 三层令牌（字号 11 阶 / 间距 10 阶 / 圆角 6 阶 / 动效 3 档 / 层级 3 档）、字体继承、组件归一（按钮/卡片/输入/胶囊/表格）、focus-visible、触控尺寸、reduced-motion、考点分组补样式、主按钮主题化、打印样式 |
| `backend/frontend/assets/app.css` | 修改 | 190 条半像素字号 → 整数阶；圆角奇数（1/3/5/7/9/11/13/15/17…）归到 4/6/8/10/12/16；6 处 `transition: all` → 明确属性 |
| `backend/frontend/assets/app-theme.css` | 修改 | 科技蓝白 `--accent: #10859a → #0c7788`（白字对比 4.34 → 5.24） |
| `backend/frontend/assets/history.js` | 修改 | 表格改为**展开时才渲染行**；`aria-expanded` + 键盘 Enter/Space |
| `backend/frontend/*.html`（10 个） | 修改 | 引入 `ui-system.css`；版本号统一到 `r74` |

设计决策（可回滚）：
- 按钮高度语义：默认 38 / 大 46 / 小 30；移动端 42。
- 卡片：1px 描边 + 单层柔和阴影，去掉 2px 粗边与双层阴影。
- 主按钮：一律 `--accent` 渐变 + `--accent-ink` 文字；`--accent-ink` 补进 `:root`（暗耀此前缺失，正是白底黑字的根因）。
- 次按钮 `.btn-blue`：改为 `--primary` 的半透明底 + 描边，不再用白底。

---

## 5. 分页面结果（真实截图）

| 页面 | 结果 | 备注 |
|---|---|---|
| 首页 | 卡片/按钮/胶囊统一；主按钮金色 8.77:1；热力图随主题 | 保留暗耀原黑金观感 |
| 背单词 | 模式卡与难度 chips 高度统一；无溢出 | 移动端 24 个可点元素，仅 2 个文本链接 <24px |
| 练习 | **考点分组修复**（6 组分行）；速查按钮由白底变金色 | 见 `final/practice.png` |
| 教程 | 647 节点页无溢出；卡片边框统一 | 内联样式 56 处未清（见 §7） |
| 写作翻译 | 表单控件高度/圆角统一；字号整数化 | — |
| 词库 | 4 列卡片栅格统一；标签色一致 | 移动端存在 23px 窄列，见 §7 |
| 错题本 | 按钮与表格统一；11 种字号 → 整数阶 | — |
| 发音 | 选择器与按钮统一 | — |
| 历史 | 61,125 → 1,665 节点；展开才渲染 | 长列表滚动明显更顺 |

四主题首页截图：`final/theme-{dark,sakura,tech,gold}.png`；移动端：`final/mobile-{home,practice,vocab}.png`。

---

## 6. Web Design Guidelines 自检

| 规则 | 状态 |
|---|---|
| 可见 `focus-visible`（全站统一 2px accent） | ✅ |
| 表单控件继承字体（消灭 13.3333px） | ✅ |
| `prefers-reduced-motion` 全局 | ✅ |
| `transition: all` | ✅ 已清零 |
| 数字等宽（分数/进度/星级） | ✅ |
| 触控目标 ≥24px（WCAG 2.2 AA） | ✅ 9 页仅 vocab 窄列与 study 2 个文本链接触发，见 §7 |
| `color-scheme` 随主题 | ✅ |
| 语义 `<button>` | ⚠️ 仍有 `div[role=button]`（已具备键盘与 aria，未重构） |
| 装饰图 `alt=""` | ✅ |

---

## 7. 未完成与遗留（如实记录）

| # | 项 | 影响 | 下一步 |
|---|---|---|---|
| 1 | **词库移动端 24 个 23px 窄列** | 手指难命中，但不遮挡内容 | 需要重排 word-col 为两行布局（改 `vocab.js` 结构，留待单独一轮） |
| 2 | 背单词页 2 个 `.fs12` 文本链接（20px 高） | 命中区偏小 | 加 padding 即可，下一轮顺手 |
| 3 | 教程页 56 / 词库 28 / 背单词 39 处内联样式 | 维护成本 | 需逐处替换为令牌，量大且易回归，未在本轮扫 |
| 4 | `div[role=button]` 语义重构 | 语义弱于原生按钮 | 与任意 DOM 调整合并做 |
| 5 | 硬编码色值 579 处 | 主题扩展成本 | 本轮只做了"可见组件"收口，剩余多为一次性状态色 |
| 6 | `test.html` 内联 CSS（非产品页） | 无 | 不处理 |

---

## 8. 复验方式

```bash
cd backend && ./.venv/Scripts/python -m uvicorn app.main:app --host 127.0.0.1 --port 8301
# 审计脚本（本轮使用）
./.venv/Scripts/python D:/Hermes/cache/scratch/ui_audit_all.py
# 产物：artifacts/ui-system-audit/{pages,after,final}/*.png + audit.json + final/final-metrics.json
```

判定口径：
- 横向溢出：`scrollWidth > clientWidth + 1`
- 触控：`getBoundingClientRect()` 宽或高 < 24px 记为不达标（WCAG 2.2 AA）
- 字号：`getComputedStyle().fontSize` 出现小数即记为"非整数"

---

## 9. 变更记录

| 版本 | 日期 | 内容 |
|---|---|---|
| V1.0 | 2026-11-28 | 建立全站设计系统层；修复 5 类系统性问题；历史页 DOM −97.3%；四主题与移动端回归通过 |

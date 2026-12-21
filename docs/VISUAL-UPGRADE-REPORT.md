# 热血打字 · 视觉升级实施报告（VISUAL-UPGRADE-REPORT）

> 版本 V1.0 · 2026-11-28
> 任务依据：`D:\GALGAME\BATTLE-TYPING-VISUAL-UPGRADE-MASTER-PROMPT.md`
> 设计基准：`BATTLE-TYPING-BLUEPRINT.md`（V1.0）+ `DESIGN-SYSTEM.md`（本轮产出）
> 结论：五个核心页面全部完成视觉重建并通过真实页面截图验收；玩法/数据契约零改动（逐条见 §12）。

---

## 1. 项目基线与读取的关键文件

| 项 | 实测值 |
|---|---|
| 工作目录 | `D:/VocaFlash-完整可运行版-20260906/VocaFlash` |
| 分支 | `main` |
| Git 状态 | 5 项未提交修改（本轮未丢弃、未提交，见下） |
| 运行方式 | `backend/.venv/Scripts/python -m uvicorn app.main:app --host 127.0.0.1 --port 8301` |
| 测试工具 | 项目内已有 Playwright（Python 版），复用，无新增依赖 |
| CSS 加载顺序 | `app.css` → `app-theme.css` → **`battle-ui.css`（本轮新增，仅 `/study`）** |

本轮实际阅读的文件：

- `BATTLE-TYPING-BLUEPRINT.md`（本人在上一轮基于代码逆向写出的蓝图，完整重读）
- `backend/frontend/assets/study.js`（战斗/地图/增益/结算全部渲染函数、`battleAttack`、`letterBoxHtml`、`bindLetterBox`）
- `backend/frontend/assets/app.css`（`.lb`、`.letter-box`、`.b-arena` 旧规则，含 `!important`）
- `backend/frontend/assets/app-theme.css`（四主题变量）
- `backend/app/core/study.py`（`start_session` 闯关/无尽取词、`answer` 判题与 FSRS）
- `backend/app/routers/study.py`、`backend/frontend/study.html`（CSS 注入点）

未提交改动（原有，未触碰）：`app/core/*.py`、`app/routers/*.py`、`app/data/*.json`、`frontend/assets/{app.css,app.js,essay.js,index.js}` 等。
本轮新增/修改：
`frontend/assets/battle-ui.css`（新增）、`frontend/assets/study.js`（模板层）、`frontend/frontend/study.html`→实际为 `frontend/study.html`（引入 CSS + 版本号）、其余 9 个 html 仅版本号 `r63 → r64`。

---

## 2. 三个 Skills：来源、安装、验证

| Skill | 来源 | 安装方式 | 落盘路径 | 验证 |
|---|---|---|---|---|
| **UI UX Pro Max** | `github.com/nextlevelbuilder/ui-ux-pro-max-skill`（npm `ui-ux-pro-max-cli`） | `npx -y ui-ux-pro-max-cli@latest init --ai universal --global` | `C:/Users/14845/.agents/skills/`（含 `ui-ux-pro-max`、`design`、`design-system`、`ui-styling`、`brand`、`banner-design`、`slides`，均带 `scripts/`、`data/`、`references/`） | `hermes config set skills.external_dirs '["C:/Users/14845/.agents/skills"]'` 后 `hermes skills list` 显示 `ui-ux-pro-max | external | enabled` |
| **Anthropic Frontend Design** | `github.com/anthropics/skills` → `skills/frontend-design/SKILL.md` | 本机已存在（`D:/Hermes/skills/creative/frontend-design`），本轮通过 `skill_view` 完整加载 | 同上 | `skill_view` 返回 `readiness_status: available` |
| **Vercel Web Design Guidelines** | `github.com/vercel-labs/agent-skills` → `skills/web-design-guidelines/SKILL.md` | `hermes skills install <raw URL> --name web-design-guidelines --yes`（扫描通过：`skills-guard-v16`，`rules: none`） | `D:/Hermes/skills/web-design-guidelines/`（`SKILL.md` + `references/command.md`） | `hermes skills list` 显示 `web-design-guidelines | community | enabled`；本轮已用其 `references/command.md` 逐条自检（§10） |

安全审查：仅使用上述官方仓库 / 官方 npm 包；未使用 `curl|bash`；未使用 sudo；未索取任何 Token；`ui-ux-pro-max` 安装后检查了目录内容（脚本 + 数据 + 引用齐全，未只拷 SKILL.md）。

---

## 3. UI UX Pro Max 的实际检索与取舍

命令（在 `~/.agents/skills/ui-ux-pro-max` 下真实执行）：

```bash
python scripts/search.py "dark fantasy rpg game ui" -d style -n 2
python scripts/search.py "dark tactical hud"          -d style -n 2
python scripts/search.py "dark fantasy gold crimson"  -d color -n 2
python scripts/search.py "game ui chinese english"    -d typography -n 2
```

| 命中 | 内容摘要 | 采用 / 拒绝 | 理由 |
|---|---|---|---|
| style `cyberpunk-ui` | 霓虹绿/品红/青、glitch、扫描线 | **拒绝** | 任务书明确禁止霓虹电竞风与 RGB 光效 |
| style `hud-sci-fi-fui` | 全息青、扫描动画、ticker | **拒绝** | 科幻 HUD 与"暗黑幻想"冲突 |
| style `dark-mode-oled` | 纯黑底、极简发光、可见焦点 | **部分采用** | 采纳"深黑 + 克制发光 + 可见焦点"；不采用纯 #000 作为唯一底色，改为分层黑曜石 |
| color（Theater/Cinema） | `#0F0F23` 底 + `#CA8A04` 聚光灯金，备注 "Dramatic dark + spotlight gold" | **采用其关系** | 项目已有品牌金 `#e8a838`，保留金色并采用"深底 + 聚光灯金"的明暗关系 |
| typography（Chinese Simplified） | Noto Sans SC + Google Fonts | **拒绝远程字体** | 任务书要求优先复用现有字体栈、避免远程字体加载风险；改为系统黑体 + `tabular-nums` 数字 |

---

## 4. 视觉方向与 Design Tokens

方向：**Ashen Arena（灰烬竞技场）**——暗黑幻想 RPG 的竞技场，学习任务优先。

落地文件：`backend/frontend/assets/battle-ui.css`（约 780 行，命名空间 `.bt-*`）。
完整 Token 表见 `DESIGN-SYSTEM.md` §2，摘要：

```
--bt-void / --bt-slate / --bt-ash / --bt-ash-hi    背景四层
--bt-gold / --bt-gold-soft / --bt-gold-line        赤金三档
--bt-ember / --bt-ember-soft                       战斗红
--bt-bone / --bt-t2 / --bt-t3                      文本三档
--bt-ok / --bt-shield                              语义色
--bt-r-sm 6 / md 10 / lg 14 / xl 18                圆角
--bt-s1…s6 4/8/12/16/24/32                         间距
--bt-fast 120ms / base 200ms / ritual 620ms        动效
```

签名元素：舞台中轴**裂隙线** + 分段式 HUD 铭牌；全页只此一处"重装饰"。

---

## 5. 五个核心页面的修改

### 5.1 模式选择页（`battleSetup`）

- 两张模式卡：独立图形区（旗帜 / 无穷，带 7% 斜纹底纹）+ 标题 + 说明 + 元信息 chips + 「进入地图 / 开始第一波」CTA 行
- 难度从"普通 chip 单选"改为两枚**试炼铭牌**：`aria-pressed` 表达选中，含差异说明文字（标准 3❤ / 简单 5❤+透视）
- 键盘：两张卡 `role="button" tabindex="0"` + `aria-label`，可点击
- 保留：进入前的未完成会话门禁（逻辑未改）

### 5.2 闯关地图（`renderCampaignMap`）

- 12 关按**四章**分组（灰烬边境 1–3 / 幽影林地 4–6 / 荒骨山脉 7–9 / 龙息深处 10–12），关卡顺序与解锁规则未变
- 统计条三段（总得分 / 已集星 / 进度），1px 分隔线，`tabular-nums`
- 节点状态：`is-done`（勾 + 绿）、`is-cur`（金边 + 「当前」角标）、`is-locked`（锁 + 62% 透明 + 解锁条件文案）、`is-boss`（奖杯 + BOSS 标签 + 赤色）
- 锁定节点 `tabindex="-1"`，键盘 Enter/Space 可触发已解锁节点
- 移动端 820px 以下转单列，节点不挤压

### 5.3 核心战斗页（`renderBattleLevel`，最高优先级）

- **HUD**：分段铭牌——退出 / ❤×N / 进度条 / 关·波 + 卡序 / 得分 / 连击火焰；数值 `tabular-nums`
- **舞台**：勇者徽记（金）+ 中轴 VS（BOSS 时变赤色 "BOSS"）+ 怪物（104px，BOSS 132px + 赤光）+ 名称与类型标签；地面椭圆阴影 + 中轴裂隙
- **控制台**：关卡标签 + 辅助按钮（听发音 / 记忆法，权重下调为 `.bt-aux`）/ 音标 / 释义 24px / 音素 chips（仅透视）/ 字母格 + 攻击按钮 / 反馈面板 / 键盘提示
- **字母格**：复用既有 `letterBoxHtml`（不破坏输入逻辑），重绘 30×44 方框；`filled` 金边、`pre` 金框、`:focus-within` 高亮；真输入框保留为透明覆盖层（读屏与键盘可用）
- **布局**：输入行三列网格 `1fr / auto / 1fr` → 字母格页面居中、攻击按钮靠右；≤560px 单列、攻击按钮整行 48px
- **修复 D6**：攻击按钮不再继承白色底，改为赤金渐变 + `--accent-ink` 文字（暗耀=深字、樱花白/科技蓝白=白字、玫瑰金=深字），实测 `rgb(232,160,166)` 等不再出现"白底黑字/浅底浅字"
- **修复新发现问题**：掉血时 HUD 心形原本要等到下一张卡才刷新 → 新增 `battlePaintHearts()` 即时重绘；护盾消耗后 buff chip 也即时刷新

### 5.4 增益选择页（`battleBuffPick`）

- 两张统一结构卡：图标块 / 名称 / 效果说明 / 「选择 →」
- Hover / Focus-visible / 键盘 Enter·Space 选择
- **边界修复**：五种增益全拥有时，原代码渲染空页（死路）→ 现显示「增益已满 · 继续挑战」按钮直接进入下一关（不新增任何 Buff、不改数值）

### 5.5 结算报告页（`finishCampLevel` / `finishBattleRun`）

- 统一 `bt-result` 结构：评级徽章（S 金色渐变 / A 金边 / B / C）+ 眉标 + 标题 + 副信息（含「新纪录」）
- 三项统计条（得分 / 最高连击 / 击杀；关卡结算为 得分 / 最高连击 / 星级）
- 击杀率圆环沿用既有 `ringSVG`
- 操作层级：主 = 再战 / 下一关（金色）；次 = 只打错词、换模式、回首页
- 胜利 / 失败两种状态均有完整版式（失败时 hero 转赤色环境光）

---

## 6. 角色与怪物资产来源 / 版权

- 全部沿用项目已有的**内联原创 SVG**（史莱姆、蝙蝠、野狼、骷髅、哥布林、幽灵、巨魔、兽人、毒蝎、巨龙），本轮未引入任何外部图片、游戏截图或商业素材。
- 勇者侧为图标徽记（Lucide 风格 `swords`），非插画。
- 未生成位图插画；无版权风险。若后续要上"角色立绘"，需另立资产规格（当前未做，如实记录）。

---

## 7. 代码变更清单

| 文件 | 类型 | 主要变更 |
|---|---|---|
| `backend/frontend/assets/battle-ui.css` | **新增**（约 780 行） | `.bt-*` 设计系统：Token、HUD、舞台、控制台、字母格、增益卡、结算、响应式、reduced-motion、四主题适配、Guidelines 合规补充 |
| `backend/frontend/assets/study.js` | 修改（模板层） | `battleSetup` / `renderCampaignMap` / `renderBattleLevel` / `battleBuffsHtml` / `battleAttack` 反馈与类名 / `battleFloatDmg` / `battleBuffPick` / `finishCampLevel` / `finishBattleRun` 的 DOM 结构与类名；新增 `battlePaintHearts()`、`BT_CHAPTERS`；新增空增益池兜底；`#bFb` 加 `aria-live` |
| `backend/frontend/study.html` | 修改 | 引入 `battle-ui.css`，版本号 `r64` |
| 其余 9 个 `frontend/*.html` | 修改 | 仅缓存版本号 `r63 → r64` |

不涉及：`app/core/*.py`、`app/routers/*.py`、数据库、`app.css`、`app-theme.css` 的既有规则。

`!important` 使用披露：仅 `.bt-console .letter-box .lb` 一族（6 条声明），原因是 `app.css:2701` 已用 `!important` 把 `.lb` 固定为"透明底 + 下划线"。作用域已锁死在战斗控制台内，不影响拼写训练等其他模式。

---

## 8. 截图索引（全部来自真实运行页面）

根目录：`artifacts/visual-upgrade/`

| 目录 | 文件 | 内容 |
|---|---|---|
| `baseline/` | `01-entry.png` `02-map.png` `03-battle.png` | 升级前基线（蓝图采集时实拍） |
| `desktop/` | `setup-1440x900.png`、`map-1440x900.png`、`battle-1440x900.png` | 桌面 1440×900 |
| `desktop/` | `setup-1366x768.png`、`map-1366x768.png`、`battle-1366x768.png` | 笔记本 1366×768 |
| `mobile/` | `*-768x1024.png` / `*-390x844.png` / `*-360x800.png` | 平板与手机 |
| `themes/` | `battle-dark.png` / `battle-sakura.png` / `battle-tech.png` / `battle-gold.png` | 四套主题 × 战斗页（含输入态） |
| `final/` | `battle-boss.png` | BOSS 战斗态（巨龙 + 赤色氛围） |
| `final/` | `buff.png` | 增益二选一 |
| `final/` | `result-victory.png` | 闯关胜利结算 |
| `final/` | `feedback-wrong.png` | 拼错反馈（掉血 + 正确写法） |
| `final/` | （失败结算见本轮交互验证截图流程，同时保留 `reference` 于 `D:/Hermes/cache/scratch/bt-v1/result-fail.png`） | 失败结算 |

度量：`artifacts/visual-upgrade/metrics.json`（各视口无横向滚动、攻击按钮高度、释义可见性、控制台错误）。

---

## 9. 四套主题验收

| 主题 | 页面底 | 释义色 | 字母格 | 攻击按钮 | 判定 |
|---|---|---|---|---|---|
| 暗耀 | `rgb(0,0,0)` | `rgb(237,237,239)` | `rgb(16,16,18)` 深灰 | 金渐变 + `rgb(27,18,4)` 深字 | 通过 |
| 樱花白 | `rgb(253,248,249)` | `rgb(44,28,35)` | `#fff` + 粉边 | 豆沙粉渐变 + **白字** | 通过（首版白字失败已修复） |
| 科技蓝白 | `rgb(245,248,252)` | `rgb(13,26,38)` | `#fff` + 蓝边 | 青蓝渐变 + **白字** | 通过 |
| 玫瑰金 | `rgb(26,16,18)` | `rgb(245,228,230)` | `rgb(46,30,34)` | 玫瑰金渐变 + 深字 | 通过 |

四套主题截图见 `themes/`，逐张目视确认无"黑块突兀 / 浅字浅底 / 深字深底"。

---

## 10. 自动化与浏览器验证结果

### 10.1 响应式（真实页面测量，`metrics.json`）

| 视口 | 横向溢出 | HUD 高 | 攻击按钮高 | 释义可见 | JS 错误 |
|---|---|---|---|---|---|
| 1440×900 | 无 | 45px | 46px | 是 | 0 |
| 1366×768 | 无 | 45px | 46px | 是 | 0 |
| 768×1024 | 无 | 45px | 46px | 是 | 0 |
| 390×844 | 无 | 79px（换行） | 48px（整行） | 是 | 0 |
| 360×800 | 无 | 79px | 48px | 是 | 0 |

### 10.2 交互回归（Playwright 实跑）

| 用例 | 结果 |
|---|---|
| 输入正确词 + Enter → 得分 +15、连击 +1、怪物死亡动画 | 通过（`score 0 → 15`） |
| 输入错误词 → 掉血 1、心形即时变灰、反馈显示正确写法 | 通过（`lost: 0 → 1`，`bt-fb-panel is-bad`） |
| 退出按钮 → 返回关卡地图 | 通过（`.bt-chapter` 存在） |
| 增益二选一 → 进入下一波 | 通过（`第 1 波清剿 → 选择一个增益 → 第 2 波`） |
| 无尽失败结算 | 通过（`止步第 2 波`，评级 C，45% 击杀率） |
| 闯关第 1 关全对结算 | 通过（`第 1 关通关`，星级展示） |
| BOSS 关最后一卡 | 通过（`BOSS · 巨龙`，舞台 `is-boss`，赤光） |
| 键盘焦点可见（Tab） | 通过（`outline: 2px solid`） |
| `prefers-reduced-motion` | 通过（`animation-duration: 0.001s`） |
| 其他模式无回归（入口 / 拼写训练） | 通过（`modeBattle`/`modeNormal` 存在；spelling 会话可开，无 pageerror） |

### 10.3 Console / 资源

- 五视口 + 四主题遍历：`pageerror` 0 条，`console.error` 0 条
- 无新增外部请求（未引入字体/图标/图片 CDN）

### 10.4 Vercel Web Design Guidelines 自检（按 `references/command.md`）

| 规则 | 状态 |
|---|---|
| 图标按钮有 `aria-label` | 通过（退出/辅助按钮均带文本；模式卡与节点带 `aria-label`） |
| 交互元素键盘可达 | 通过（Enter/Space 绑定） |
| 可见 focus-visible | 通过（2px 实线） |
| `prefers-reduced-motion` | 通过 |
| `transition: all` | 未使用 |
| 数字 `tabular-nums` | 通过（得分/星级/进度） |
| 长文本处理 | 通过（释义 `word-break`，节点名称换行） |
| 空状态 | 通过（空增益池有了安全出口；锁定节点有原因文案） |
| `color-scheme` | 通过（按主题声明） |
| 触控延迟 | 通过（`touch-action: manipulation`） |
| 语义 HTML（`<button>` 优先） | **部分未达标**：模式卡/地图节点/增益卡为 `div[role=button]`（需承载块级内容），已补键盘与 ARIA，未改 `button` 元素 |

---

## 11. 未完成项、阻塞与风险（如实记录）

| # | 项 | 原因 | 影响 | 处理 |
|---|---|---|---|---|
| U1 | 角色/怪物未升级为插画级美术 | 环境无图像生成通道；不引入版权素材 | 怪物仍为既有内联 SVG（已统一发光/尺寸/受击反馈） | 如需立绘需单独资产规格 |
| U2 | 语义化 `<button>` 未完全替换 | 卡片内含块级内容，`<button>` 不允许 | 键盘与读屏可用，但语义层级略弱 | 已记录，后续可用 `<button>` + 内部 `span/div` 布局重构 |
| U3 | 中途刷新不可续战（蓝图 D3） | 属于玩法/状态机改动，本轮禁止 | 误刷新需重开该关 | 未改，保持现状 |
| U4 | L 键听发音未实现（蓝图 D1） | 属于新增交互逻辑，非视觉 | 注释承诺与实现不一致 | 未改，建议下一轮补 |
| U5 | 错词未落错题本（蓝图 D2） | 数据契约改动，本轮禁止 | 打完整局后无法回看错词 | 未改，结算页保留"只打错词"入口 |
| U6 | 远程字体未接入 | 主动拒绝（加载风险/隐私） | 无 | 维持系统字体栈 |

无"假截图 / 假测试"：所有截图来自 `127.0.0.1:8301` 真实页面，度量数字由 Playwright 读取 DOM 计算。

---

## 12. 玩法与学习逻辑不变声明

| 维度 | 是否改动 | 证据 |
|---|---|---|
| 计分 `(10+combo×5)×mult` | 未改 | `battleAttack` 计算式与原文一致 |
| 连击→护盾（3 连击） | 未改 | 同上 |
| 生命 / 复活 / 铁壁上限 | 未改 | 数值与判定分支未动 |
| 星级 / 评级阈值 | 未改 | `finishCampLevel` / `finishBattleRun` 计算块未动 |
| 关卡表 / 波次词数 / BOSS 位置 | 未改 | `CAMP_LEVELS`、`battleStageWords` 未动 |
| 增益效果与池 | 未改（仅空池兜底 UI） | `B_BUFFS` 未动 |
| 取词规则（专升本核心词、长度排序、关卡切片） | 未改 | `backend/app/core/study.py` 零改动 |
| 判题严格性（大小写/空格/连字符全等） | 未改 | 未触碰 `answer()` |
| FSRS 排程与 quality 语义 | 未改 | 未触碰 `srs_review` 调用 |
| API 路径 / 请求响应契约 | 未改 | 仅前端模板变化 |
| 会话类型 / 数据库结构 | 未改 | 无迁移 |

唯一的行为性改动（非玩法数值）：
1. 掉血与护盾消耗时 HUD **即时**刷新（原先延迟到下一张卡）——纯显示层。
2. 增益池为空时新增「继续挑战」按钮——避免死路，不新增 Buff、不改奖励。

---

## 13. 复验命令

```bash
# 启动
cd backend && ./.venv/Scripts/python -m uvicorn app.main:app --host 127.0.0.1 --port 8301

# 视觉验收（本项目已有 Playwright）
./.venv/Scripts/python D:/Hermes/cache/scratch/bt_capture.py
# → artifacts/visual-upgrade/{desktop,mobile,themes}/ + metrics.json

# 交互回归（等价脚本已执行于本轮）
# 输入正确词 score+15；错误词 lost+1；退出回地图；Buff 二选一；结算页按钮可用
```

---

## 14. 变更记录

| 版本 | 日期 | 内容 |
|---|---|---|
| V1.0 | 2026-11-28 | 首轮视觉升级落地：设计系统 + 五页重建 + 四主题适配 + 五视口验收 + 缺陷 D6 修复 |

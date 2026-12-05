# 热血打字 · 设计系统（DESIGN-SYSTEM）

> 版本 V1.0 · 2026-11-28 · 适用范围：`/study` 页「热血打字」全部界面
> 实现：`backend/frontend/assets/battle-ui.css`（新增，命名空间 `.bt-*`）+ `study.js` 模板
> 原则：只扩展，不推翻。四套主题（暗耀 / 樱花白 / 科技蓝白 / 玫瑰金）必须同时成立。

---

## 一、视觉方向

**Ashen Arena（灰烬竞技场）**——暗黑幻想 RPG 的竞技场，而不是"红色皮肤的背单词网页"。

| 维度 | 决定 |
|---|---|
| 情绪 | 克制、仪式感、力量感；不喧闹、不低龄 |
| 隐喻 | 每一次拼写 = 一次挥剑；词是唯一的武器 |
| 色彩策略 | 黑曜石底 + 赤金主强调 + 余烬红只用于"伤害/危险/BOSS" |
| 字体策略 | 不引入远程字体；中文用系统黑体，数字统一 `tabular-nums`，标签用 10.5px 大写字距 |
| 信息层级 | 释义 > 输入与攻击 > 反馈 > 生命/进度/连击 > 角色与环境 > 装饰 |
| 动效节奏 | Micro 120–200ms / Combat 260–300ms / Cinematic 620ms（仅 BOSS 与结算） |
| 签名元素 | 舞台中轴「裂隙线」+ 分段式 HUD 铭牌；其余保持安静 |

明确拒绝（本轮已排除）：紫蓝渐变 SaaS 风、玻璃拟态、全屏霓虹、持续闪烁粒子、每个元素都加边框+发光。

---

## 二、设计 Token

全部定义在 `.bt-page` 作用域，值优先继承主题变量，保证四套皮肤自动适配。

| 组 | Token | 默认/来源 | 用途 |
|---|---|---|---|
| 背景 | `--bt-void` | `color-mix(--bg 92%, #000)` | 舞台下沉底 |
| | `--bt-slate` | `--panel` | 常规卡片 |
| | `--bt-ash` | `--panel-2` | 抬升面/字母格 |
| | `--bt-ash-hi` | `--panel-3` | 高亮面 |
| 金属 | `--bt-gold` | `--accent` | 主操作、星级、得分 |
| | `--bt-gold-soft` | `gold 30%` | 低强度描边 |
| | `--bt-gold-line` | `gold 42%` | 分隔线/悬停边 |
| 战斗 | `--bt-ember` | `--danger` | 掉血、BOSS、危险 |
| | `--bt-ember-soft` | `ember 22%` | 危险底 |
| 文本 | `--bt-bone` | `--text` | 主文字 |
| | `--bt-t2` | `--dim` | 次文字 |
| | `--bt-t3` | `--faint` | 弱化/标签 |
| 语义 | `--bt-ok` | `--ok` | 命中/完成 |
| | `--bt-shield` | `primary 85% + white` | 护盾 |
| 线 | `--bt-line` | `--border` | 常规边框 |
| | `--bt-line-soft` | `text 8%` | 轻分隔 |
| 圆角 | `--bt-r-sm/md/lg/xl` | 6 / 10 / 14 / 18px | 格 / 卡 / 大卡 / 面板 |
| 间距 | `--bt-s1…s6` | 4 / 8 / 12 / 16 / 24 / 32px | 全站统一 |
| 动效 | `--bt-fast/base/ritual` | 120 / 200 / 620ms | 三档曲线 |
| 层级 | `--bt-z-stage/fx/hud` | 1 / 5 / 10 | 舞台、浮字、HUD |

> 约束：新代码不得出现散落的色值字面量；需要新色时先加 Token。

---

## 三、组件与状态

### 3.1 按钮

| 组件 | 类 | 状态覆盖 |
|---|---|---|
| 主攻击 | `.bt-attack` | default / hover(brightness) / active(下沉2px) / focus-visible(2px bone) / disabled(grayscale) |
| 结果主操作 | `.bt-result-actions .btn-primary` | 同攻击按钮金色梯度 |
| 次操作 | `.btn-ghost` / `.btn-blue` | 沿用既有体系 |
| 辅助 | `.bt-aux` | default / hover(金边) / focus-visible |
| 图标退出 | `.bt-hud-quit` | default / hover / focus-visible |

文字色跟随 `--accent-ink`：深色主题深字、浅色主题白字（修复"白底黑字/浅底浅字"）。

### 3.2 HUD

`.bt-hud`：分段铭牌（退出 · 生命 · 进度 · 关/波 · 得分 · 连击）

- 数值 `font-variant-numeric: tabular-nums`，分数变化不抖动
- 连击 `is-lit`（≥2）/ `is-hot`（≥4）；只换色，不做持续闪烁
- 生命：`.bt-heart` / `.bt-heart.lost`（降透明 + 缩小），掉血即时重绘（`battlePaintHearts`）
- 移动端允许换行，高度 79px；桌面 45px

### 3.3 舞台

`.bt-stage`（`is-boss` 变体）

- 结构：勇者徽记 · 中轴 VS/BOSS · 怪物 + 名称标签
- 地面椭圆阴影 + 中轴裂隙（唯一装饰，BOSS 转赤色）
- 受击 `is-hit`（260ms 抖动，`prefers-reduced-motion` 下禁用）
- 怪物：`.bt-mon` 104px / BOSS 132px + 外发光；`is-hit` / `is-counter` / `is-dead`
- 浮动伤害：`.bt-dmg.is-good/.is-bad/.is-shield`，860ms 上浮消散

### 3.4 挑战控制台

`.bt-console` = 头（关卡标签 + 辅助按钮）+ 词面 + 输入行 + 反馈 + 键盘提示

- 词面：音标 13px `--bt-t3`；释义 24px/800 `--bt-bone`（移动端 21px）；音素 chips 仅 `xray`
- 字母格：复用既有 `letterBoxHtml` 结构，重绘为 30×44 方框；`filled`（金边）与 `pre`（提示字母）区分
- 真输入框保留（透明覆盖层），键盘与读屏可用；`:focus-within` 高亮底部线
- 反馈：`.bt-fb-panel.is-good/.is-bad` + `aria-live="polite"`
- 输入行布局：三列网格 `1fr / auto / 1fr`，字母格在页面正中，攻击按钮靠右；≤560px 单列、按钮整行 48px

### 3.5 地图

- 章节头：名称 + 关号区间 + 一句氛围说明（不新增玩法数值）
- 节点 `.bt-node`：状态 `is-done / is-cur / is-locked / is-boss`；当前关带「当前」角标；锁定 `tabindex=-1` + 原因文案
- 统计条 `.bt-map-stats`：三段等宽、1px 分隔、`tabular-nums`

### 3.6 增益与结算

- `.bt-buff-card`：图标 / 名称 / 效果 / 选择动作四段统一结构；空池显示「增益已满 · 继续挑战」（安全恢复，不新增 Buff）
- `.bt-result`：评级徽章（S 金色渐变 / A 金边 / B 常规 / C 弱化）+ 标题 + 三项统计 + 击杀率环 + 主次操作
- 评级不用颜色单独表意，始终带字母或星数

---

## 四、排版

| 角色 | 规格 |
|---|---|
| 眉标 | 10.5px / 700 / `letter-spacing: .16em` / 大写 / `--bt-t3` |
| 页面标题 | 既有 `h1` 规格（不改） |
| 卡片标题 | 16px / 800 |
| 正文 | 12.5–13px / 1.6 |
| 数据 | 20–22px / 800 / `tabular-nums` |
| 单词释义 | 24px / 800 / 1.35 / `text-wrap: pretty` |
| 字母 | 等宽字体栈 `--mono`，18px |

标点：省略号统一 `…`；不使用直引号做装饰。

---

## 五、动效清单

| 名称 | 时长 | 触发 | reduced-motion |
|---|---|---|---|
| `btSwing` | 300ms | 命中（勇者出刀） | 关闭 |
| `btMonHit` | 300ms | 命中（怪物晃动） | 关闭 |
| `btMonCounter` | 300ms | 拼错（怪物反击） | 关闭 |
| `btShake` | 260ms | 拼错（舞台抖动） | 关闭 |
| `btDmg` | 860ms | 伤害浮字 | 保留位移但 1ms |
| `btFbIn` | 180ms | 反馈面板出现 | 1ms |
| 星级逐个点亮 | 320ms × 3 | 结算 | 1ms |

只动画 `transform` / `opacity`；不使用 `transition: all`。

---

## 六、无障碍基线

- 所有按钮有可见 `focus-visible`（2px 实线，偏移 1–2px）
- 字母格输入保留真实 `<input>` + `aria-label="拼写单词"`
- 反馈区 `aria-live="polite"`；生命 `aria-label="生命 x / y"`
- 地图节点 `aria-label="第 N 关 XXX（未解锁）"`，键盘 Enter/Space 可触发
- `prefers-reduced-motion: reduce` → 全场动画 1ms 并禁用抖动
- `color-scheme` 随主题声明（暗色滚动条/原生控件正确）
- 触摸设备 `touch-action: manipulation`，取消双击缩放延迟

---

## 七、主题适配矩阵

| 主题 | 舞台 | 字母格 | 攻击按钮 | 备注 |
|---|---|---|---|---|
| 暗耀 dark | 黑曜石 → 纯黑渐变 + 金环境光 | 深灰方框 + 金边填充 | 金色渐变 + 深字 | 与既有品牌一致 |
| 樱花白 sakura | 白 → 浅粉渐变 + 粉环境光 | 纯白方框 + 粉边 | 豆沙粉 + 白字 | 浅色下加边框对比 |
| 科技蓝白 tech | 白 → 浅蓝渐变 + 青环境光 | 纯白方框 + 蓝边 | 青蓝 + 白字 | 同樱花白策略 |
| 玫瑰金 gold | 深玫瑰黑渐变 + 粉铜光 | 深玫瑰方框 | 玫瑰金 + 深字 | 与暗耀区分 |

---

## 八、落地约束（给后续 Agent）

1. 新增样式只写 `.bt-*`，不得改 `app.css` 既有选择器行为。
2. 需要压过 `app.css` 的 `!important`（当前仅 `.lb` 一族）时，作用域必须锁在 `.bt-console` 内。
3. 不改动：计分、连击、血量、Buff 数值、星级/评级公式、取词规则、接口契约、状态机。
4. 装饰上限：每屏最多一个"重装饰"元素（当前是舞台裂隙）。

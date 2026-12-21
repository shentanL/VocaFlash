# 皮肤系统（THEME-SYSTEM）

> 2026-11-26 · 4 套皮肤 · 只换配色，不改布局与字号

## 一、四套皮肤

| key | 名称 | 画布 | 强调色 | 定位 |
|---|---|---|---|---|
| `dark` | 暗耀 | `#0a0e14` 近黑 | 琥珀 `#e8a838` | 默认，原设计 |
| `sakura` | 樱花白 | `#fdf8f9` 樱白 | 樱粉 `#d4648a` | 浅色，长时段阅读不刺眼 |
| `tech` | 科技蓝白 | `#f5f8fc` 冷白 | 青 `#0d8fa8` + 蓝 `#1f6fb2` | 浅色，冷静专注 |
| `gold` | 土豪金 | `#15110a` 棕黑 | 金 `#f0c95a` | 暗色，庆祝感 |

## 二、层级结构（关键）

```
app.css        ← 原文件，一字未改。暗耀用的就是它 → 像素级等同改版前
app-theme.css  ← 主题层。526 条差异声明，全部以 :is([data-theme="sakura"],[data-theme="tech"],[data-theme="gold"]) 开头
                 暗耀不匹配任何一条 → 一条都不生效
```

**"暗耀 = 改版前"是这样保证的：** 暗耀下 `app-theme.css` 对页面零影响。实测把该文件整份从 DOM 移除前后，body / 顶栏 / 卡片 / 输入框 / 按钮 / 教程正文的计算样式**逐项完全相同**（差异表为空）。

浅色与金色皮肤 = `app.css` + `app-theme.css` 叠加：主题变量块 + 526 条组件覆盖。

1. 全部组件颜色原本硬编码在 `app.css`（`rgba(232,168,56,.08)` 之类约 370 处）。本轮统一改成：
   - `color-mix(in srgb, var(--accent) 8%, transparent)` —— 主色/强调/成功/危险/警告的半透明
   - `color-mix(in srgb, var(--tint-fg) 6%, transparent)` —— 白色浮层（暗主题白、亮主题墨）
   - `color-mix(in srgb, var(--bg) 80%, transparent)` —— 顶栏底色
2. 四套皮肤只覆盖 `:root` 那一组变量 → 组件自动跟随，零重复样式。
3. 变量清单：`--bg --panel --panel-2 --panel-3 --border --border-strong --text --dim --faint --primary(--deep/-edge) --accent(--hi/-edge/-ink) --ok(--hi/-edge/-dim) --danger(--edge/-dim) --warn --tint-fg --glow-1 --glow-2 --nav-bg --side-bg`

## 三、切换与持久化

- 入口：顶栏调色板图标（`#themeBtn`）→ 弹窗 4 个色卡。
- 存储：`localStorage["vf_theme"]`，值非法时回落 `dark`。
- 无闪烁：`app.js` 在 `<head>` 同步加载，文件顶部立即 `document.documentElement.dataset.theme = ...`。
- 键盘：Esc 关闭弹窗；色卡带 `aria-pressed`。

## 四、实测结果（2026-11-26）

| 检查 | 结果 |
|---|---|
| 4 套 `body` 背景 / 文字色 | 各自正确（`rgb(10,14,20)` / `rgb(253,248,249)` / `rgb(245,248,252)` / `rgb(21,17,10)`） |
| 顶栏底色 | 跟随 `--bg` 80% 半透明，4 套均正确 |
| 首页右侧栏卡片 | 跟随 `--side-bg`（暗 `#08080a` / 樱 `#fff5f7` / 科技 `#eff6fe` / 金 `#26200f`） |
| 弹窗 4 个色卡 + 名称 | 正确，点击切换生效 |
| 持久化 | `localStorage` 写入/读回一致 |
| 浅色主题 8 个页面 × 2 套 | 深色块扫描 **0 个**，横向溢出 0，console error 0 |
| 对比度修复 | 「速查」按钮（`--text` 底 + `--bg` 字）、logo 徽章、`.today-card` 按钮、`.input`、`.tut-li`、滚动条 |

## 五、新增变量说明

| 变量 | 用途 | 暗主题 | 浅主题 |
|---|---|---|---|
| `--tint-fg` | 所有"提亮/压暗"半透明层的基准色 | `#fff` | 墨色（同 `--text`） |
| `--accent-ink` | 强调色按钮上的文字 | `#3a2a05` | `#fff` |
| `--glow-1/2` | 页面顶部两团环境光 | 琥珀 / 蓝 | 粉 / 蓝 |
| `--nav-bg` | 顶栏背景 | `rgba(10,14,20,.86)` | 各自浅色 88–90% |
| `--side-bg` | 首页右栏卡片 | `#08080a` | 各自 `panel-2` |

## 六、扩展新皮肤

在 `app.css` 追加一段：

```css
[data-theme="mytheme"] {
  --bg: ...; --panel: ...; --panel-2: ...; --panel-3: ...;
  --border: ...; --border-strong: ...;
  --text: ...; --dim: ...; --faint: ...;
  --primary: ...; --primary-deep: ...; --primary-edge: ...;
  --accent: ...; --accent-hi: ...; --accent-edge: ...; --accent-ink: ...;
  --ok: ...; --ok-hi: ...; --ok-edge: ...; --ok-dim: ...;
  --danger: ...; --danger-edge: ...; --danger-dim: ...; --warn: ...;
  --tint-fg: ...; --glow-1: ...; --glow-2: ...; --nav-bg: ...; --side-bg: ...;
}
```

再在 `app.js` 的 `THEMES` 数组加一项（`key/name/chip/bg`），选择器自动出现第 5 张卡。

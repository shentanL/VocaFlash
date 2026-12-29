# Animal Island UI 主题落地说明

> 参照：`guokaigdg/animal-island-ui`（MIT，React 组件库）
> 本项目是原生 HTML/CSS/JS（无构建、无 React），因此按官方 `docs/design-system/` 的 tokens、七个设计法则、硬规则与逐组件像素规格，**用纯 CSS 完整移植**为最后一层主题，而不是引入 React 运行时。
> 落地日期：2026-12-29

## 一、新增/修改文件

| 文件 | 作用 |
|---|---|
| `backend/frontend/assets/animal-island.css` | Animal Island 全站主题层：tokens（光/暗）、字体、导航、按钮、卡片、表单、Tabs、标签、进度条、弹窗、通知、首页、错题纸面、教程、周测、Coach 等所有组件覆写 |
| `backend/frontend/assets/animal-island.js` | 注入官方 Modal 用的 SVG blob `#animal-modal-clip` |
| `backend/frontend/assets/fonts/animal/*.woff2` | 官方字体：Nunito（500/700/900）+ Noto Sans SC 拉丁/中文（400/500/700） |
| `backend/frontend/assets/app.js` | 主题系统改为 Animal Island：`light` 海岛奶油（默认）/ `dark` 海岛夜灯；新存储键 `vf_animal_theme`，主题弹层文案「切换主题」 |
| `backend/frontend/*.html`（11 个产品页） | `animal-island.css` 在全部样式之后加载（含 `home-v3.css` / `weekly-v4.css` 之后）；`animal-island.js` 在 `ui-moments.js` 后加载；`app.js` 版本号同步 |
| `backend/frontend/assets/animal-island.css` 中的 `--animal-*` / `--tile-*` | 官方色板 + 13 色 pastel 图案卡 tile 变量（光/暗双套） |

## 二、官方设计法则逐条落地

| 法则 | 落地位置 |
|---|---|
| 1. 大地棕文字 + 薄荷青主色 + 奶油羊皮纸背景；绝不纯黑/冷灰 | `:root` tokens：`#794f27` / `#725d42` / `#8a7b66`，主色 `#19c8b9`，页面 `#f8f8f0`，内容卡 `rgb(247,243,223)`，全站波点背景 |
| 2. 圆角最小 12px；按钮/输入 50px 药丸 | `.btn` 全尺寸 `border-radius:50px`；输入/下拉/文本域 `50px`；卡片 20px；Tab/chip 50px |
| 3. 3D 像素堆叠阴影只给 primary / danger-primary | `.btn.btn-primary` `0 5px 0 #bdaea0`（hover 6px/上浮，active 1px/下沉）；`.btn` 其他仅 `--animal-shadow-soft` / `--animal-shadow-base` |
| 4. Nunito + Noto Sans SC，按钮/标题 700-900，不用细字重 | 本地 9 个 woff2 @font-face；`--mono` 也映射到 Nunito（不混用等宽字体） |
| 5. 动效 0.15–0.35s，`cubic-bezier(0.4,0,0.2,1)` | 全站 `--ease` 改为 Animal ease；卡片 hover 上浮 2px、按钮上浮 1px/下沉 2px |
| 6. 焦点：输入黄色 / 按钮青色，绝不蓝色 | input focus `box-shadow: 0 3px 0 #e0b800, 0 0 0 3px rgba(255,204,0,.15)`；按钮 `outline: 2px solid #19c8b9` |
| 7. 禁止直角、纯黑、冷蓝、无阴影扁平 | 所有原有深色/冷蓝硬编码表面均有 cream / tile 覆写；无圆角 0 交互元素 |

## 三、组件级像素落地

- **Button**：primary 奶油面 + 棕字 + 5px 棕褐堆叠阴影；hover 上浮/阴影 6px，active 下沉 2px/阴影 1px；default/dashed/ghost 软阴影；danger 柔红；ok 绿色 pastel；blue 蓝色 pastel。
- **Card**：`rgb(247,243,223)`、20px 圆角、无 box-shadow、hover 只上浮 2px + 边框变深；首页统计与侧卡使用 13 色 pastel 波点图案卡（Pattern Card）。
- **Title（缎带标题）**：所有 `.page-head h1` 变为绿色燕尾缎带（`#27d039` 正面 / `#20992a` 燕尾 / 透视 `rotateX(3deg)` / 900 字重），移动端自适应缩窄。
- **Input**：白色/奶油药丸输入框，无 3D 阴影；hover 棕褐下沿阴影，focus 黄色下沿 + 黄色光晕（`#ffcc00`），占位符 400 字重。
- **Tabs**：奶油大圆角容器 + 2px 棕边；active 实心青绿药丸 `#0cc0b5` + 奶油字；能力页沿用 `ui-moments` 滑块，滑块改为 Animal 青绿胶囊。
- **Tag / Pill / Chip**：50px 药丸 + 1.5px 暖边；gold/green/blue/red/faint 对应官方 pastel 色板；Chip active 实心青绿 + 3px 立体下沿。
- **Progress**：官方点状奶油轨道 + 2px 沙色描边 `#e2d6bd`；填充薄荷渐变 `#3dd4c6 → #19c8b9 → #14b6a8` + 顶部内高光；保留 `Tide Progress` 微光。
- **Modal**：严格使用官方 SVG blob `clip-path: url(#animal-modal-clip)`；42–52px 内边距、奶油纸面、棕字、暖色投影；确认按钮为游戏黄 `#ffcc00`（Theme 弹层、词库详情、续学弹层、错题录入等全部生效）。
- **Notification / Toast**：四类 pastel 通知底色 + 同色系描边 + 18px 圆角，对应官方 `--animal-notification-*`。
- **Switch/Checkbox/Radio**：项目现有原生控件随主题改为暖色/圆角/强调色（无冷蓝焦点）。
- **首页 v3**：`#app` 点状奶油底；Hero 卡改薄荷波点 Pattern Card；侧栏为黄/绿 Pattern Card；4 个统计卡分别为蓝/绿/黄/橙 pastel Pattern Card；进度条/快捷入口/能力摘要/历史热力图均奶油化；保留所有既有 ID、顺序与单一主 CTA。
- **能力页**：`home-v3.css` 必须放在 `animal-island.css` 之前（`ability.html` 已调整），否则旧 `.ability-shell .card` 深色 `!important` 会反超。
- **错题本**：原「暗色答题卡」`exam-paper` 改为奶油试卷纸（虚线边框 + 纸面点阵），选项填涂用 Animal 绿/红，解析用黄色便签；Tutorial 页面标签/代码块/练习块同步奶油化。
- **学习/周测/练习/写作/历史/发音/教程**：统一奶油底、药丸按钮、圆角卡、pastel 标签；`weekly-card`、`ref-ex`、`tut-li`、`coach-*`、`gv-*`、`weekly-input` 等原深色表面逐个覆写。
- **主题**：`light`（默认，`data-theme="light"`）与 `dark`（`data-theme="dark"`）；暗色使用官方 warm wood surfaces / cream text / mint accents / gold focus 色板，全站组件跟随 CSS 变量自动切换。

## 四、验证与注意

- 字体：本地 `fonts/animal/` 9 个 woff2，不依赖外网 Google Fonts，离线可用。
- 弹窗 SVG defs 只注入一次（`#animalModalClipDefs`），所有 `.modal` 共用。
- 首页数字滚筒保持工作：`.vf-odo span { font-size: inherit; color: inherit; }` 已在 `ui-moments.css` 中覆盖 `.hv-load span` 的 14px 规则。
- 浏览器实测（1440×900 / 390×844）：11 个产品页无横向溢出；亮色/暗色首页、词库、能力、教程、教程课时、错题、练习、周测、主题弹层、词库 blob 弹层均已截图核对；自动扫描无残留深色块与浅字深底/深字浅底问题。
- 已知既有测试失败：`tests/test_frontend_security.py::test_shared_api_has_timeout_and_no_auto_retry`（`app.js` GET 重试逻辑，改版前就存在，本次未触碰 API 层）；其余 3 项通过。
- 后续新增页面：把 `animal-island.css` 放在**最后一个** `<link rel="stylesheet">`，`animal-island.js` 放在页面脚本之前；禁止再引入旧 `[data-theme=sakura/tech/gold]` 皮肤。

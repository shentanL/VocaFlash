# UI 灵感库与 VocaFlash 落地记录

> 维护日期：2026-12-28（GitHub star / license 经 GitHub API 核验）
> 目标：持续收集可复用的交互与动效灵感，并只把适合 VocaFlash「暗黑学习工作站 / Lamp」气质的细节落到前端。
> 关联：`docs/DESIGN-SYSTEM.md`、`backend/frontend/assets/ui-moments.css`、`backend/frontend/assets/ui-moments.js`

## 一、核心灵感库（类似 `guanmo-ai/ui-moments`）

### 1. 交互/动效画廊（优先看）

| 仓库 | Star | 许可 | 值得借鉴什么 | 对 VocaFlash 的用法 |
|---|---:|---|---|---|
| [guanmo-ai/ui-moments](https://github.com/guanmo-ai/ui-moments) | 814 | MIT | 144 个精选交互 + 181 个组件示例；原生 HTML/CSS/JS 可拆。代表：Odometer Stepper、Tide Progress、Leaf Tabs、Copy Button、Like Burst、Ripple Pad、Hold to Confirm、Ink Switch | **动效主来源**：滚筒数字、进度潮汐、Tab 滑块、复制按钮、粒子反馈、点击水波 |
| [guokaigdg/animal-island-ui](https://github.com/guokaigdg/animal-island-ui) | 5,311 | MIT | 完整「Animal Island」奶油羊皮纸 × 薄荷青 × 大地棕设计系统（React，原生可移植）：Button/Card/Title 缎带/Modal blob/Tabs/Input/Progress/Notification/Tag/字体与光暗主题 | **当前全站主视觉（2026-12-29）**：完整移植为 `assets/animal-island.css`，说明见 `docs/ANIMAL-ISLAND-STYLE.md` |
| [DavidHDev/react-bits](https://github.com/DavidHDev/react-bits) | 55,265 | GitHub 标 NOASSERTION，复用前查仓库许可 | 大量动效组件：Spotlight Card、Border Glow、Bounce Cards、Magic Bento、Particle 背景 | 首页主卡柔光、卡片轻抬升；只迁移交互思想，不引入 React |
| [magicuidesign/magicui](https://github.com/magicuidesign/magicui) | 24,617 | MIT | Animated Number、Marquee、Particles、Dock、Bento 等；Motion + Tailwind 生态 | 数字滚动与细节反馈的备选参考 |
| [uiverse-io/galaxy](https://github.com/uiverse-io/galaxy) | 15,799 | MIT | 社区投稿的海量 HTML/CSS 控件（按钮、开关、输入框、加载态） | 先看交互形态再自己写原生实现；不要直接堆社区风格组件 |
| [nolly-studio/cult-ui](https://github.com/nolly-studio/cult-ui) | 8,270 | MIT | 150+ 动画化 shadcn/ui 组件，偏设计工程师审美 | Tab/菜单/弹层的过渡参考 |
| [ibelick/motion-primitives](https://github.com/ibelick/motion-primitives) | 7,358 | MIT | 可组合的 motion 原语，动效克制、接口简洁 | 动效曲线与进入/退出节奏参考 |
| [imskyleen/animate-ui](https://github.com/imskyleen/animate-ui) | 5,582 | GitHub 标 NOASSERTION，复用前查仓库许可 | 把常见控件做成可安装动画版本（Tabs、Switch、Accordion） | 能力页 Tab 滑块、后续开关控件 |
| [unovue/inspira-ui](https://github.com/unovue/inspira-ui) | 5,162 | MIT | Vue/Nuxt 动画组件库，很多动效可翻译为原生 CSS/JS | 背景纹理、文字/卡片效果备选 |
| [keenthemes/reui](https://github.com/keenthemes/reui) | 4,766 | MIT | 设计感较强的 shadcn kit，1000+ 免费 pattern | 表单、设置面板、列表密度参考 |
| [danielpetho/fancy](https://github.com/danielpetho/fancy) | 3,393 | MIT | Fancy Components：滚动/文字物理/2D 小实验 | 未来首页或庆祝页的轻量实验 |
| [educlopez/smoothui](https://github.com/educlopez/smoothui) | 1,196 | MIT | 弹簧感与顺滑微交互组件 | 按钮/弹层弹簧参数参考 |

### 2. 组件与版式资源（备查）

| 仓库 | Star | 许可 | 说明 |
|---|---:|---|---|
| [shadcn-ui/ui](https://github.com/shadcn-ui/ui) | 131,854 | MIT | 可访问组件基础与组件规范 |
| [juliangarnier/anime](https://github.com/juliangarnier/anime) | 76,643 | MIT | 原生 JS 动画引擎（若微动效复杂化可考虑） |
| [saadeghi/daisyui](https://github.com/saadeghi/daisyui) | 43,293 | MIT | Tailwind 组件库；适合查组件状态语言 |
| [motiondivision/motion](https://github.com/motiondivision/motion) | 37,587 | MIT | Motion（原 Framer Motion）官方库；动效曲线/API 参考 |
| [greensock/GSAP](https://github.com/greensock/GSAP) | 33,258 | 自定义商业许可（非 MIT，使用前读许可） | 复杂时间线动画参考 |
| [pmndrs/react-spring](https://github.com/pmndrs/react-spring) | 29,424 | MIT | 弹簧物理动画参考 |
| [markmead/hyperui](https://github.com/markmead/hyperui) | 12,298 | MIT | Tailwind CSS v4 免费组件 |
| [cosscom/ui](https://github.com/cosscom/ui)（Origin UI） | 11,399 | MIT | 大量复制即用的界面模式，适合查空态/表单/设置页 |
| [darkroomengineering/lenis](https://github.com/darkroomengineering/lenis) | 18,073 | MIT | 平滑滚动；仅在需要整页沉浸滚动时考虑 |
| [merakiuilabs/merakiui](https://github.com/merakiuilabs/merakiui) | 2,696 | MIT | 响应式 Tailwind 组件（RTL 友好） |
| [tabler/tabler-icons](https://github.com/tabler/tabler-icons) | 23,146 | MIT | 7000+ SVG 图标，补充 `app.js` 的图标路径 |
| [lucide-icons/lucide](https://github.com/lucide-icons/lucide) | 26,819 | GitHub 标 NOASSERTION（仓库内 ISC），复用前确认 | VocaFlash 现有 SVG 图标的风格基准 |
| [tailark/blocks](https://github.com/tailark/blocks) | 2,366 | MIT | shadcn 营销区块；当前项目不采用营销落地页风格 |

### 3. 站点型灵感库（非代码仓库，按需浏览）

- [Uiverse](https://uiverse.io/) — 社区 HTML/CSS 控件海水
- [21st.dev](https://21st.dev/) — 组件灵感与 registry
- [Hover.dev](https://hover.dev/) — 动画 UI kit 演示
- [Codrops](https://tympanus.net/codrops/) — 前沿交互实验与教程
- [Motion 文档与示例](https://motion.dev/) — 动效原则与参数
- [Fancy Components](https://www.fancycomponents.dev/) — 小实验型交互
- [Animata](https://animata.design/) — 动画组件画廊

> 站点内容版权与许可各不相同：只借鉴交互思路；要复制代码时回到对应 GitHub 仓库核对 LICENSE。

## 二、已落地到 VocaFlash 的 UI Moments

实现集中在两个独立文件，不改学习逻辑、不改后端：

- `backend/frontend/assets/ui-moments.css`
- `backend/frontend/assets/ui-moments.js`（暴露 `window.VocaMoments`）

| 灵感 | VocaFlash 落地位置 | 具体表现 |
|---|---|---|
| **Odometer Stepper** | 首页 `index.js` → `.hv-load b` | 今日张数用数字滚筒从 0 滚到目标值；`prefers-reduced-motion` 直接显示结果 |
| **Spotlight Card / Magnet Grid** | 首页 `.hv-hero-main` | 桌面指针在主卡上移动时出现克制的金色柔光；触屏不触发 |
| **Ripple Pad** | 全站 `.btn / .chip / .tab-btn / .hv-link / .hv-pill / .theme-card` | pointerdown 从点击点扩散水波；全局事件委托，零逐元素绑定 |
| **Tide Progress** | `.pbar > div`、`.hv-path-goal i`、`.deck-pbar > i` | 进度条上一条缓慢潮汐微光，不改变进度计算 |
| **Leaf Tabs** | 能力页 `#abilTabs`（`ability.js` 调用 `VocaMoments.tabs`） | Tab 激活块以弹簧曲线滑到新位置 |
| **Copy Button** | 词库详情弹层「复制单词」 | 复制单词 → 按钮变为勾选「已复制」+ `burstOn` 粒子 + toast，1.5s 后还原 |
| **Like Burst / 完成粒子** | 复用既有 `app.js: burstOn` | 复制成功、完成页、连胜火焰沿用原有粒子反馈，不重复造轮子 |
| **Magnet hover** | `.hv-stat` / `.hv-link` | 悬停轻微抬升 + 边框暖色；reduced-motion 下关闭 |

## 三、克制原则（避免 UI 过载）

1. **零 emoji**：所有图标继续走 `app.js` 的 `ICON_PATHS` SVG。
2. **不改学习语义**：动效只做反馈，不延迟提交/判分/导航；不使用 Hold to Confirm / Swipe to Confirm 之类阻塞主操作的模式。
3. **全站尊重 `prefers-reduced-motion`**：`ui-moments.css` 与 `ui-moments.js` 均有降级。
4. **暗色 Lamp 气质优先**：新样式全部使用 `--accent`、`--ok`、`--border` 等既有 CSS 变量，不引入外来配色和字体。
5. **性能**：纯 CSS 动画 + 少量 pointer 事件；不做全屏粒子、WebGL、滚动劫持。
6. **许可**：MIT 仓库可参考/迁移并保留来源说明；NOASSERTION 或自定义许可仓库只作思路参考，复制代码前必须核对 LICENSE。

## 四、后续候选（未落地）

- **Detent Dial / Notch Slider**：用于音量/发音速度档位（当前发音只有单按钮，等有速度选择再做）。
- **Pull Cord Lamp / Ink Switch**：主题切换器的进阶形态；当前已有 4 皮肤选择弹层，避免重复入口。
- **Step Track / Domino Row**：能力页「四维训练」进度或学习路径打卡点；先观察现有卡片密度，不增加装饰负担。
- **Paper Plane Send**：写作翻译提交按钮的发送完成态；需确认不会干扰现有 AI 判分流程。
- **Hold to Confirm**：仅考虑用于不可逆操作（删除生词本等），当前没有必须引入的高风险操作。

## 五、新增灵感库记录模板

```md
| [owner/repo](https://github.com/owner/repo) | ★ stars | license | 1-2 句话说明值得看什么 | 可借鉴到哪个页面/组件（或「仅备查」） |
```

新增后必须：
1. 核对仓库真实 URL、star 与 LICENSE（GitHub API/页面）。
2. 若落地代码，在提交/文档注明来源灵感与是否直接复用（优先只迁移思想，自己按现有 tokens 重写）。
3. 在浏览器 1440×900 与 390×844 实测无横向溢出、无控制台报错、reduced-motion 正常。

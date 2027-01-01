# VocaFlash Asset Bible · Cartoon Mechanical Workshop

## 原创角色设定（mascot-main / mascot-avatar）
- 物种：短毛猫，头大身小，3/4 正面视角。
- 毛色：焦糖棕 #c08a58 → #8c5b38，口鼻/胸前奶油色 #fff7e8 → #eed4af。
- 标志物：蓝绿色机械护目镜（#9df0e3 → #38c2bd → #178a94），金色镜框；额头三道深棕虎斑。
- 服饰：红橙色工坊外套/围巾。
- 载具：红橙色小型学习工程车（#f05b3c → #d43e27），深色轮胎、金色轮毂、铆钉、旗帜；无任何《喵星大作战》标志/角色/贴图。
- 性格：专注、可靠、鼓励；不嘲讽用户。
- 资产为手写 SVG 矢量，无外部图片来源、无版权第三方素材、无 AI 生成文字/乱码。

## 资产清单
| 文件 | 尺寸/viewBox | 用途 | 说明 |
|---|---|---|---|
| `backend/frontend/assets/workshop/mascot-main.svg` | 1000×860 | 首页中央主视觉 + 主 CTA 后景 | 猫驾驶机械车、旗帜、方向盘、烟圈 |
| `backend/frontend/assets/workshop/mascot-avatar.svg` | 256×256 | 侧栏品牌头像 | 同款护目镜/毛色 |
| `backend/frontend/assets/workshop/workshop-bg.svg` | 1600×900 | 首页场景背景 + 内页半透明背景 | 天空、云、远山、港口吊臂、木屋、仓库、木箱、地面 |
| `backend/frontend/assets/workshop/arena-banner.svg` | 1400×360 | 首页每周竞技场横幅 | 紫蓝竞技场、城堡、旗帜、光晕 |
| `design/reference/dashboard-reference.webp` | 1672×941 | 视觉验收基准（只读） | 用户提供，不用于页面背景 |

## 图标与颜色
- 功能图标沿用项目内联 Lucide stroke SVG（`app.js` `ICON_PATHS`），统一线宽/圆角；能力卡用固定彩色圆角方块：词义蓝 #66a9e5、回忆青 #36b99f、拼写紫 #a77ad7、语境红 #e56c5f。
- 卡片纸板：`#fff1e3` → `#fce8d4`，描边 `#d7a77f`，底边厚度 `#b98562`；主 CTA 橙黄渐变 `#ffc34f → #e98c2d`；侧栏深棕 `#594244`；周测紫蓝 `#5c4b6d`。
- 动效：按钮按压 120ms 下压、卡片 hover 160ms 抬升、猫车 4.5s 轻微上下浮动；`prefers-reduced-motion` / 设置「减少动效」全部停止。

## 版本与来源
- v1.0（2026-12-31）：根据 `VocaFlash_Complete_UI_Blueprint_v1.md` + 参考图手写 SVG 资产；无第三方下载、无游戏原素材。
- 旧 Animal Island 海岛资产（`island-background/`）保留用于 `light` / `dark` 主题，未删除。

## v2.0（2027-01-01）生成美术接入
- 18 项规格素材落在 `backend/frontend/assets/art/`（见 `docs/ASSET_MANIFEST.md`）：生成式 3D 卡通机械猫、5 张工坊背景、4 张页面插画、2 张空状态、SVG Logo、2 张装饰 Sprite Sheet。
- 生成来源：智谱 BigModel `cogview-3-flash`（项目已有 `ZHIPU_API_KEY` 免费额度，无新增付费服务）；透明通道用本地 `rembg` 处理后再次检查棋盘格边缘；背景裁掉底部水印条。
- 使用位置：首页 `#wsScene` + 主控 PNG；所有内页 `body[data-ws-page]::before` 路由背景；`/study` 队列面板与单词卡工坊条；`/vocab` 卡片缩略图（真实词图优先，缺失用生成插画兜底）；`/practice`、`/wrongs` 页头插画；`/weekly` 报告背景。
- 旧的 4 个手写 workshop SVG 保留作原资产与兜底，不删除。

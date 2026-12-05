# STATE · battle-visual-next

> 每阶段结束更新。最近更新：2026-11-28 · 阶段 5 完成

## 阶段 0 · 基线

- 项目根：`D:/VocaFlash-完整可运行版-20260906/VocaFlash`
- 分支：`main`；`git status --short` 共 75 项（用户既有改动 + 上轮视觉升级），本轮不丢弃、不 reset
- 服务：`uvicorn 127.0.0.1:8301`（本轮复用，未清库）
- 浏览器工具：项目内 Playwright（Python 版），复用
- 图像生成通道：**不可用** — 8188 / 7860 / 8080 / 3000 均拒绝连接，无 ComfyUI / SD 目录
- Skills：`ui-ux-pro-max`（`~/.agents/skills`，已配置 `skills.external_dirs`）、`frontend-design`（内置 `D:/Hermes/skills/creative/`）、`web-design-guidelines`（`D:/Hermes/skills/`）

## 阶段 1 · Skills 验证与调用

- `hermes skills list` 三项均 `enabled`
- 本会话新增可见：`ui-ux-pro-max`、`design-system`、`ui-styling`、`web-design-guidelines` 等（系统提示已刷新）
- 实际调用：`python scripts/search.py "dark fantasy arena background" -d style`、`"game character silhouette" -d style`、`-d color`、`-d ux`（结果见 IMPLEMENTATION-REPORT §4）

## 阶段 2 · 上轮视觉验收

- 8 态截图：模式选择 / 地图 / 普通战斗 / BOSS 战斗 / 增益 / 胜利 / 失败 / 移动端
- 产出：`reports/VISUAL-AUDIT.md`（12 条问题，P0=0，P1=3 已修，P2=9 记录）

## 阶段 3 · 美术能力与资产

- 图像生成：不可用（已探测，见上）
- 产出：`reports/ART-DIRECTION.md`、`ART-GENERATION-PROMPTS.md`、`ASSET-MANIFEST.json`
- 原创矢量：`hero-knight.svg`（勇者）、`arena-ember.svg`（第一章竞技场环境）、`slime-v2.svg`（史莱姆重绘）——**矢量样板，非栅格插画**

## 阶段 4 · 集成

- 新增资产映射层 `BT_ART`（`study.js`）
- 加载顺序：`<img>`（若配置）→ `onerror` 回退既有内联 SVG
- 已集成：勇者矢量、史莱姆矢量、竞技场背景层（仅第 1 关 / 第 1 波生效，其余沿用 fallback）

## 阶段 5 · 回归（已完成）

- 5 视口：无横向滚动；`pageerror` / `console.error` 均为 0；攻击按钮 46/48px 均在屏内
- 四主题：真实截图 + DOM 色值双证
- 功能：拼对即时 +15 分、拼错即时掉 1 心、退出回地图、增益二选一、胜利/失败/BOSS 全部通过
- 回退实测：移除 `<img>` 后底层 SVG 由 `display:none` 恢复为 `block`（等价于 onerror 路径）
- 未触碰 D1/D2/D3（见 `reports/NEXT-LOGIC-TASKS.md`）

## 交付物

- `reports/VISUAL-AUDIT.md` / `ART-DIRECTION.md` / `ART-GENERATION-PROMPTS.md` / `ASSET-MANIFEST.json` / `IMPLEMENTATION-REPORT.md` / `NEXT-LOGIC-TASKS.md` / `regression.json`
- 资产：`backend/frontend/assets/battle-art/{hero-knight,slime-v2,arena-ember}.svg`
- 截图 25 张（baseline / desktop / mobile / themes / integrated）

## 下一步（唯一动作）

- 若后续获得栅格生成通道：按 `ART-GENERATION-PROMPTS.md` 产出 6 张图 → 放入 `assets/battle-art/` → 在 `BT_ART` 中填 `src` 即可生效，无需改渲染逻辑

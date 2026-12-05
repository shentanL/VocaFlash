# 未纳入本轮的逻辑任务（NEXT-LOGIC-TASKS）

> 本轮按任务书明确排除。测试中确认这些问题**仍然存在**，此处只记录，不修改。

| ID | 任务 | 现状证据 | 影响 | 建议实现要点 |
|---|---|---|---|---|
| D1 | `L` 键听发音 | `study.js` 中 `battleListenRef` / `spellListenRef` 有赋值与注释，但全库无 `keydown` 监听 `key === "l"` | 注释承诺的快捷键不可用 | 全局 keydown：焦点不在输入框时按 L 调 `battleListenRef()`；需避免与字母格输入冲突 |
| D2 | 错词写入错题本 | `answer()` 无错题写入；`battleS.wrong` 仅内存数组 | 一局结束后错词丢失，只能当场「只打错词」 | 复用练习错题表，加 `source=battle`；注意去重与复习排程不要被二次污染 |
| D3 | 刷新后续战 | `battleS` 仅内存；localStorage 只存地图进度 | 误刷新 = 本关重来 | 存 `{session_id, level, i, hp, score, combo, buffs, wrong}`；进入时询问续战；需后端允许复用未结束会话 |
| D4 | 语义化 `<button>` 重构 | 模式卡 / 地图节点 / 增益卡为 `div[role=button]` | 语义弱于原生按钮（已补 ARIA + Enter/Space） | 改 `<button type="button">` + 内部 `span` 布局；需重置 button 默认样式 |
| D5 | 结算页留白 | `integrated/result-victory-v2.png` 内容高约 560px | 大屏观感偏空 | 垂直居中，或补「本关词表」（需后端返回本关词清单） |
| D6 | 角色立绘栅格化 | 当前仅矢量（`hero-knight.svg` / `slime-v2.svg`） | 与"插画级"预期有差距 | 按 `ART-GENERATION-PROMPTS.md` 生成后放入 `battle-art/`，改 `BT_ART` 的 src 即可 |

## 触发条件

- D1/D2/D3 属于行为改动，必须单独一轮并附回归测试，不与视觉改动混提。
- D4 建议与任意一次 DOM 结构调整合并，避免两轮重复验证。
- D5 依赖后端字段，需要先确定是否值得新增接口。

# 美术生成提示词包（ART-GENERATION-PROMPTS）

> 用途：交给任意具备图像生成能力的工具（本地 SD/ComfyUI、Firefly、Midjourney 等）逐张生成。
> 现状：本轮环境**无图像生成通道**，以下 6 条为可直接使用的完整提示词，未生成任何栅格图片。
> 统一负面词（每条都要带）：`text, letters, words, watermark, logo, UI, frame, border, multiple characters, collage, split image, neon, purple gradient, glassmorphism, chibi, cartoon, cute, photorealistic human face, gore, extra limbs, blurry, low contrast`
> 统一风格锚（每条都要带）：`mature stylized dark fantasy 2.5D game art, painterly texture, matte metal and worn leather, warm gold key light from upper-left, ember rim light from below, muted palette (charcoal #14120F, ember gold #E8A838, crimson #C0563A, bone #EFE6D8), clean silhouette readable at 64px, consistent world`

---

## 1. 勇者 · 挑战者（hero-knight）

**中文说明**：全身板甲剑士，破损赤红披风，头盔 T 型金色面光不露脸，单手直剑竖举右侧。

```
A lone armored challenger standing in three-quarter view facing slightly right, full body, head to boots, worn plate armor of matte gunmetal steel with a cracked crimson cloak falling behind, closed great helm with a narrow T-shaped visor glowing warm gold, right hand holding a straight single-handed sword point-up, blade steel with a bright white edge line, crossguard and pommel of ember gold, subtle battle wear and scratches, no face visible, heroic but weathered posture, {style anchor}, transparent background, character sheet framing with 8% margin, 3:4 aspect, 1024x1365, crisp edges for alpha cutout, {negatives}
```

| 参数 | 值 |
|---|---|
| 比例 | 3:4（1024×1365） |
| 背景 | 透明 |
| 落位 | `assets/battle-art/hero-knight.webp` |
| 注意 | 剑不超出画面；披风不被裁切；主体占画面高度 85% |

## 2. 普通怪物 01 · 史莱姆（slime）

```
A single gelatinous slime creature, rounded teardrop body, translucent moss-green jelly with a softly glowing pale-green inner core, two small dark eyes with tiny specular dots, restrained neutral expression, glossy top highlight arc, three small drips at the base, wet floor contact shadow, {style anchor}, transparent background, centered single subject, 1:1, 1024x1024, {negatives}
```

| 参数 | 值 |
|---|---|
| 比例 | 1:1（1024×1024） |
| 背景 | 透明 |
| 落位 | `assets/battle-art/slime.webp` |

## 3. 普通怪物 02 · 蝙蝠怪（bat）

```
A single cave bat monster, wings half-spread in a threat pose, leathery membrane with visible vein structure, charcoal fur body, two amber eyes, small fangs, hooked claw feet, subtle ember rim light on wing edges, {style anchor}, transparent background, centered single subject, 1:1, 1024x1024, {negatives}
```

| 落位 | `assets/battle-art/bat.webp` |
|---|---|
| 注意 | 翼展不超过画布 90%，避免裁切 |

## 4. 普通怪物 03 · 哥布林（goblin）

```
A single goblin elite warrior, stocky hunched build, mottled olive skin, crude leather harness with bone clasps, jagged iron cleaver held low in right hand, long pointed ears, narrow cunning eyes, three-clawed feet, {style anchor}, transparent background, centered single subject, 1:1, 1024x1024, {negatives}
```

| 落位 | `assets/battle-art/goblin.webp` |
|---|---|
| 注意 | 与史莱姆同批次生成，保持同一光向与材质语言 |

## 5. 章节 BOSS · 巨龙（dragon）

```
A single imposing dragon boss, quadrupedal wyrm with folded wings, deep crimson and charcoal scales with molten gold cracks along the chest, horned skull with narrow glowing amber eyes, smoke curling from nostrils, heavy forelimbs planted, tail coiled behind, overwhelming scale and weight, {style anchor}, transparent background, centered single subject, 4:5, 1024x1280, {negatives}
```

| 落位 | `assets/battle-art/dragon-boss.webp` |
|---|---|
| 注意 | 需要明显"体型压迫感"；不要人类姿态；不要多龙头 |

## 6. 战斗环境 · 灰烬边境竞技场（arena）

```
A wide empty dark fantasy arena at dusk, ruined stone colonnade on both sides, jagged distant mountain silhouettes, cracked ground with a faint glowing fissure at center, drifting ember particles, thin fog layer, warm gold light pool at the center floor, no characters, no UI, cinematic 16:9 composition with clear negative space in the middle for characters, {style anchor}, 16:9, 1600x900, {negatives}
```

| 落位 | `assets/battle-art/arena-ember.webp` |
|---|---|
| 注意 | 中央留空（角色站位）；地平线约在画面 68%；整体亮度低，避免抢释义 |

---

## 生成与验收流程（建议）

1. 先跑 **第 1 条（勇者）** 与 **第 6 条（环境）**，确认风格锚有效，再批量生成其余 4 条。
2. 逐张检查：透明背景是否干净、主体是否完整、边缘是否锯齿、是否有文字/水印、是否同光向。
3. 导出：PNG（透明）→ 转 WebP（lossless 或 q=90）；长边压到 1024–1400；单张目标 < 300KB。
4. 放入 `backend/frontend/assets/battle-art/`，文件名与 `ASSET-MANIFEST.json` 一致。
5. 无需改代码：`study.js` 的 `BT_ART` 已按文件名映射，缺失或加载失败会自动回退既有 SVG。
6. 记录生成工具、日期、模型版本、seed、提示词（保留在 `generated-assets/source/`）。

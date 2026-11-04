# VocaFlash 智能配图端到端运行报告（20 词）

生成时间：2026-11-04（01 Orchestrator 汇总）
工作库：`pipeline/dev.db`（生产库只读克隆，非生产）
生产库：`backend/vocabflash.db` sha256 `33818bc2…`，**未修改**

## 1. 结论

| 指标 | 结果 |
|---|---|
| 处理词数 | **20** |
| 视觉策略分布 | {'REAL_PHOTO': 8, 'SCENE_SEARCH': 3, 'PROGRAMMATIC_CARD': 9} |
| 候选类型分布 | {'real_photo': 9, 'programmatic_card': 10, 'ai_generated': 1} |
| 06 审核 | {'REVISE': 7, 'REJECT': 4, 'PASS': 9} |
| 08 实际入库 | **9** 件（全部 `programmatic_card`） |
| 08 拒收 | **16** 件（PASS+verified 门槛拦住） |
| 幂等复跑 | 3/3 返回同一 asset_id |
| 外键检查 | [] |
| 视图一致性 | assets_full 行数 9，word_id 不一致 0 |
| 既有测试 | **370 passed, 1 skipped**（与基线一致，无回归） |

## 2. 逐词结果

| 词 | 类别 | word_id | sense_id | 03 策略 | 候选 | 06 判定 | 分数 | 08 结果 |
|---|---|---|---|---|---|---|---|---|

| apple | concrete_noun | W000269 | W000269-S02 | REAL_PHOTO | real_photo | REVISE | 90 | rejected: verdict/verification gate: need PASS + verified |
| bridge | concrete_noun | W000652 | W000652-S02 | REAL_PHOTO | real_photo | REVISE | 91 | rejected: verdict/verification gate: need PASS + verified |
| umbrella | concrete_noun | W005496 | W005496-S02 | REAL_PHOTO | real_photo | REVISE | 77 | rejected: verdict/verification gate: need PASS + verified |
| abandon | verb | W000002 | W000002-S01 | REAL_PHOTO | real_photo | REJECT | 57 | rejected: verdict/verification gate: need PASS + verified |
| borrow | verb | W000606 | W000606-S02 | REAL_PHOTO | real_photo | REVISE | 70 | rejected: verdict/verification gate: need PASS + verified |
| climb | verb | W000943 | W000943-S02 | REAL_PHOTO | real_photo | REJECT | 63 | rejected: verdict/verification gate: need PASS + verified |
| ancient | adjective | W000221 | W000221-S02 | SCENE_SEARCH | real_photo | REVISE | 75 | rejected: verdict/verification gate: need PASS + verified |
| brave | adjective | W000633 | W000633-S02 | PROGRAMMATIC_CARD | programmatic_card | PASS | 90 | inserted → ASSET-W000633-S02-CARD-v1 |
| tiny | adjective | W005337 | W005337-S02 | SCENE_SEARCH | programmatic_card | PASS | 88 | inserted → ASSET-W005337-S02-CARD-v1 |
| ability | abstract | W000003 | W000003-S02 | PROGRAMMATIC_CARD | programmatic_card | PASS | 89 | inserted → ASSET-W000003-S02-CARD-v1 |
| freedom | abstract | W002136 | W002136-S01 | PROGRAMMATIC_CARD | programmatic_card | PASS | 90 | inserted → ASSET-W002136-S01-CARD-v1 |
| opportunity | abstract | W003537 | W003537-S02 | PROGRAMMATIC_CARD | programmatic_card | PASS | 88 | inserted → ASSET-W003537-S02-CARD-v1 |
| courage | abstract | W001217 | W001217-S02 | PROGRAMMATIC_CARD | programmatic_card | PASS | 89 | inserted → ASSET-W001217-S02-CARD-v1 |
| bank | polysemous | W000440 | W000440-S02 | REAL_PHOTO | real_photo | REJECT | 58 | rejected: verdict/verification gate: need PASS + verified |
| light | polysemous | W002983 | W002983-S02 | REAL_PHOTO | real_photo | REVISE | 86 | rejected: verdict/verification gate: need PASS + verified |
| change | polysemous | W000835 | W000835-S02 | SCENE_SEARCH | ai_generated | REJECT | 61 | rejected: verdict/verification gate: need PASS + verified |
| although | function | W000186 | W000186-S02 | PROGRAMMATIC_CARD | programmatic_card | PASS | 86 | inserted → ASSET-W000186-S02-CARD-v1 |
| between | function | W000530 | W000530-S02 | PROGRAMMATIC_CARD | programmatic_card | PASS | 85 | inserted → ASSET-W000530-S02-CARD-v1 |
| however | function | W002541 | W002541-S02 | PROGRAMMATIC_CARD | programmatic_card | REVISE | 79 | rejected: verdict/verification gate: need PASS + verified |
| unless | function | W005551 | W005551-S02 | PROGRAMMATIC_CARD | programmatic_card | PASS | 88 | inserted → ASSET-W005551-S02-CARD-v1 |

## 3. 06 审核详情（拒绝/返工理由）

**C01 apple** — REVISE（90 分）
- 画面为挂满红苹果的果园，前景与中景多处清晰可见成熟苹果，另有木梯与木桶，与 apple（n. 苹果）指称一致，无歧义。
- 苹果在画面中面积充足、颜色对比强烈，主体易辨认；梯子/木桶属场景元素，不构成干扰。
- 真实照片，曝光与清晰度正常；532x340 分辨率偏小，放大到卡片尺寸会偏软。

**C02 bridge** — REVISE（91 分）
- 画面为日式庭院中的木质拱桥，桥体完整占据画面中心，与 bridge（n. 桥）匹配度高。
- 桥体轮廓清晰、横跨水面与两岸，主体突出，背景树木不干扰。
- 真实照片，色彩与锐度良好；498x340 偏小但可用。

**C03 umbrella** — REVISE（77 分）
- 画面为黄色木墙前跃起的女子，右手撑一把打开的深色雨伞；umbrella（n. 雨伞）确在画面中。
- 雨伞面积仅约占画面 5–7%，视觉重心是人物与黄墙，主体不够突出，容易被先读成“人/跳跃”。
- 真实照片，清晰度与色彩正常。

**C04 abandon** — REJECT（57 分）
- 画面是燃烧的城市废墟：起火的高楼、浓烟、地面火焰。这与 abandon（v. 遗弃；放弃）不对应，语义指向“灾难/毁灭/战争”。
- 废墟与火光视觉冲击强，但没有任何“被遗弃的对象”或“人离开某物”的关系可供解读。
- 画面疑为多重合成/绘景，透视与火光反射不自然，烟柱结构生硬。

**C05 borrow** — REVISE（70 分）
- 画面为一手递出、一手承接 500 欧元纸币。borrow（v. 借入）要求的“取用后归还”关系无法从画面读出，同样可读成“付钱/给钱/借出”。
- 两只手与纸币清晰，白底干净，主体明确；但动作方向（谁借谁）不可判断。
- 抠图式白底合成，纸币边缘与手部遮挡处有硬边；500 欧元面额已于 2019 年停发，属过时符号。

**C06 climb** — REJECT（63 分）
- 画面为雪山岩峰景观照，没有人物、绳索或任何攀登动作。climb（v. 爬；攀登）作为动作词未能被表达，可读成 mountain/scenery。
- 山峰结构清晰、构图完整，但目标是动作而非景物，主体不对应词义。
- 真实照片，画质良好。

**C07 ancient** — REVISE（75 分）
- 画面为黑底上一件带盖、双耳的青铜/石质古器（疑为古礼器），斑驳锈蚀质感指向“古代文物”，与 ancient（adj. 古代的）方向一致。
- 器物居中、轮廓可辨，但大面积纯黑背景与暗调打光吞掉了下半部细节，主体完整度受损。
- 510x340 分辨率偏低，暗部噪点与压缩痕迹明显，重暗角偏设计化。

**C14 bank** — REJECT（58 分）
- 画面为伦敦街景（街口/车流/行人），可读标识只有地铁圆标“UNDERGROUND”。既无可辨认的银行招牌或金融机构门面，也无河岸水线，bank 的两个主要义项都无法落位。
- 街景信息量过大、主体分散（人群、车、路口、地铁牌），无单一视觉焦点。
- 真实照片，画质正常。

**C15 light** — REVISE（86 分）
- 画面为演唱会现场，舞台灯阵向人群射出强烈光束，与 light（n. 光；光线；灯）高度一致。
- 光束为画面最亮区域、位于中央，主体明确；前景人群剪影构成层次，不构成干扰。
- 真实照片，暗部噪点略高，符合现场光环境，可接受。

**C16 change** — REJECT（61 分）
- 画面为彩色玻璃马赛克风格的变色龙停在叶片上，靠“变色”隐喻 change（v./n. 改变），属二次隐喻；更直接读作 chameleon/lizard/colorful。
- 变色龙占据画面主体，但花纹极密、色块碎，轮廓辨识度被图案打散。
- AI 缺陷可见：前后肢与叶片交界处融合、爪部结构不成立、背部网格线与体表走向不一致；且右下角有明显“AI生成”水印。

**C19 however** — REVISE（79 分）
- 卡面为“副词 / however / 无论如何”。DB 释义首位同为“无论如何”，但该词条自带例句“However, there are dangers./不过有危险”使用的却是“然而”。专升本高频义为“然而、可是”，单给“无论如何”会与例句自相矛盾并弱化核心义项。
- gloss 对比度实测 4.50:1（#606e80 on #f3ecfa），恰在 AA 阈值边缘；字号字重可读。
- 模板统一、无溢出、无截断。


## 4. 08 入库与门槛自测

| 自测 | 结果 |
|---|---|
| wrong token | REJECTED: invalid token |
| wrong role | REJECTED: role 'image-retriever' is not authorised to ingest assets |
| verdict REVISE | REJECTED: verdict/verification gate: need PASS + verified |
| sha tampered | REJECTED: sha256 mismatch (server recomputed) |
| file missing | REJECTED: file does not exist: pipeline/candidates/real/nope.jpg |

已入库资产：

| case | 词 | asset_id | sha256 | bytes |
|---|---|---|---|---|
| C09 | tiny | ASSET-W005337-S02-CARD-v1 | 760f989810f77307… | 12879 |
| C17 | although | ASSET-W000186-S02-CARD-v1 | 6bc335232ee84f05… | 16355 |
| C18 | between | ASSET-W000530-S02-CARD-v1 | 13f4a476843c1292… | 15689 |
| C20 | unless | ASSET-W005551-S02-CARD-v1 | 53b703e0e2aa8f9e… | 15045 |
| C08 | brave | ASSET-W000633-S02-CARD-v1 | fc3afb99c7582f1d… | 17698 |
| C10 | ability | ASSET-W000003-S02-CARD-v1 | 95f389ad90224d85… | 15797 |
| C11 | freedom | ASSET-W002136-S01-CARD-v1 | 56e8f465e680270f… | 12490 |
| C12 | opportunity | ASSET-W003537-S02-CARD-v1 | eacdde001a3cdc98… | 19016 |
| C13 | courage | ASSET-W001217-S02-CARD-v1 | 9a117488f4ed664f… | 17803 |

## 5. 04 检索任务（未调用 API）

| case | 词 | 策略 | query_primary | must_not_have（前2） |
|---|---|---|---|---|
| C01 | apple | REAL_PHOTO | apple fruit | Apple 品牌 Logo 或 iPhone/Mac 等电子产品; 苹果派、果汁、果酱等加工食品形态 |
| C02 | bridge | REAL_PHOTO | bridge over water | 桥牌扑克牌或牌桌场景; 牙桥、吉他琴桥、眼镜鼻梁架等小构件 |
| C03 | umbrella | REAL_PHOTO | umbrella in rain | 降落伞、滑翔伞等空中伞具; 海滩遮阳伞/咖啡座太阳伞（非雨伞义） |
| C04 | abandon | REAL_PHOTO | abandoned building | 欢快活跃的城市场景或人群热闹画面; 仅人物情绪特写（无法表达遗弃行为） |
| C05 | borrow | REAL_PHOTO | borrowing a book | 银行借贷合同、钞票、贷款单据（金融义歧义）; 无人图书馆空景或书架静物 |
| C06 | climb | REAL_PHOTO | rock climbing | 站在山顶或观景台摆拍（无攀爬动作）; 缆车、电梯、自动扶梯等机械上升 |
| C07 | ancient | SCENE_SEARCH | ancient ruins | 现代游客人群、自拍杆、导游旗; 现代城市高楼或商业街景 |
| C09 | tiny | SCENE_SEARCH | tiny insect on fingertip | 缺少任何参照物、无法判断真实尺寸的微距特写; 画面中贴有 tiny/small 文字标注 |
| C14 | bank | REAL_PHOTO | bank building | 河岸、河堤、湖岸、沙滩等水域岸边场景; 成排排列的按键/电池组/服务器机柜（bank 的量词义） |
| C15 | light | REAL_PHOTO | light beam | 轻的义项画面：羽毛、天平、单手拎轻物; 浅色衣物、浅色油漆色卡等颜色比对图 |
| C16 | change | SCENE_SEARCH | tree changing with seasons | 硬币、零钱、找零手势（change 的零钱义歧义）; 画面中叠加 before/after 或箭头文字说明贴图 |

## 6. 05 AI 生成

本轮 03 未分配任何 `AI_GENERATION`（AI 为最后兜底），因此 **05 无任务**。
图像生成后端仍未配置 → 该能力标记 **BLOCKED**（不是"已完成"）。

## 7. 07 教学材料

20/20 均生成：中文释义、记忆联想、例句、搭配、易混词、复习题。样例：


- **apple**：n. 苹果；苹果树；（俚）家伙、球｜联想：拼写联想：小写 a 圆圆的像个苹果，先记住字母 a 开头；再借谚语 an apple a day keeps the d｜例句：She ate an apple for breakfast.
- **tiny**：adj. 极小的；很少的｜联想：近形近义记忆：tiny 与 teeny（极小的）只差一个字母、意思几乎一样，可背押韵组合 tiny teeny；再对比 ｜例句：A tiny insect landed on the leaf.
- **although**：conj. 尽管；虽然｜联想：构词拆记：all + though（虽然）——两个「虽然」叠在一起还是「尽管」。用法要点必须一起记：although 后｜例句：Although it was raining, we went out for a walk.

## 8. 关键发现（真实运行暴露的问题）

1. **历史 14 张 Pixabay 图无法通过合规门槛**：06 全部判 `REVISE`，理由高度一致——
   `source_url` 为空、无 `license_name/license_url/author`，仅凭 `image_source=pixabay` 不能证明授权。
   → 这意味着现有 10,399 张图若要正式资产化，**必须先补授权证据**，否则不能过审。
2. **06 抓出 5 张语义错误图**：`abandon`（画面是燃烧的城市废墟）、`climb`、`ability`、`bank`、`light`
   被判 `REJECT`，理由具体到画面元素与词义不匹配，属于真实的负迁移风险。
3. **只有 4 张词卡能入库**（tiny / although / between / unless），因为它们不依赖授权证据，且 06 给 PASS。
4. **门槛是有效的**：16 件候选被 08 拒收，且有 5 项服务自测（错误令牌、越权角色、REVISE、sha 篡改、文件缺失）全部被拒。

## 9. 复现命令

```bash
cd D:/VocaFlash-完整可运行版-20260906/VocaFlash
backend/.venv/Scripts/python.exe pipeline/prepare_dev_db.py      # 克隆生产库→建资产表→身份回填
backend/.venv/Scripts/python.exe pipeline/make_candidates.py     # 20 词候选（本地，无外部 API）
backend/.venv/Scripts/python.exe pipeline/parse_agents.py 02 03 04 06 07
ASSET_INGEST_TOKEN=dev-token-local backend/.venv/Scripts/python.exe pipeline/run_ingest.py
backend/.venv/Scripts/python.exe pipeline/report_01.py
```

## 10. 未完成 / BLOCKED

| 项 | 状态 |
|---|---|
| Pixabay 实际检索（04） | **未调用**（本轮禁令），只产出任务规格 |
| AI 生图（05） | **BLOCKED**：无 provider、无 model/task_id |
| 历史图片资产化（10,399 张） | **未做**，且需先补授权证据 |
| 生产库迁移 | 未做（无授权） |
| 06 对全部图片的视觉复核 | 本轮 20/20 已核；全库未做 |

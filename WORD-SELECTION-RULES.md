# VocaFlash 背单词 · 单词抽选机制完整规则

> 版本：2026-12-05 · **V2.1**（抽词引擎改造：统一配额 / 风险分档排序 / 数据驱动准入 / 回访平衡 / 可观测性）
> 依据：全部规则来自代码实读（`backend/app/core/study.py`、`db.py`、`scheduler.py`、`level.py`、`plans.py`、`eligibility.py`、`palace.py`），不是文档推断。
> 标注约定：**VERIFIED** = 代码可查；**NOTE** = 实现细节/已知差异。

---

## 0. 一图看懂：一次「标准学习」的取词流程

```
① 读配额（plans.py / level.py）
      每日新词上限 _nd、复习上限 _rd、每轮目标 round_total
      新词 = min(_nd - 今日已学新词, 新词池剩余)；降量模式再压到 2
      复习 = round_total - 新词
                │
② 老词回访槽：复习配额 15%（≥3 张，配额 <10 不启用）
      从「≥21 天没看过」的词里按 last_review 最久优先取（含已掌握）
                │
③ 到期队列 due_words：due_date ≤ 今天 且 未掌握
      排序 = 遗忘风险 R ÷ 真题频率因子（越小越先）
      多取 20 张缓冲 → 剔除「昨天被拉来凑数」的强化练习词 → 截回配额
                │
④ 到期不够 → 补足 learned_words
      第一轮：只看「未来 7 天内会到期」，排除近 3 天出现过
      第二轮：放宽到全部已学未掌握，仍排除近 3 天出现过
                │
⑤ 新词 new_words_tiered
      难度档 0~3（学习进度/掌握率/近 7 天正确率 + 心流 ±1）
      按 基础:核心:提高 比例分层取词，层内按 真题频率↓、长度↑、字母序
      某层不足 → 基础→核心→提高 顺序补齐
                │
⑥ 新词不够（被准入规则过滤）→ 差额转为复习卡补足
                │
⑦ 排序成卷
      复习块：R 升序 → 有图优先 → 当日种子扰动 → 前 2 张热身（最短最熟）
              → 形近/同义词至少隔 5 张 → 回访卡均匀插入（每 ⌊复习数/回访数⌋ 张一张）
      新词块：有图优先（稳定排序，保持先易后难）
      昨日未完成的卡（同词库、跨天、上一场）→ 提到最前
                │
⑧ 答题
      答错 → 排到本轮尾部重学一次（重学再错不再排）
      quality < 5 → 自动进生词本
      正式复习 → 更新 FSRS；强化练习（未到期被补进来）→ 只记录不改排程
```

---

## 1. 四个「词池」与边界

| 池 | 定义 | 代码 | 用途 |
|---|---|---|---|
| 浏览池 | 词库全部词 | `query_words` | 词库页浏览/搜索，**不走**学习过滤 |
| 学习池 | 词库 + 黑名单排除 + 分库规则 + 准入规则 | `db.pool_count` / `pool_learned_count` | 进度分母、二轮判定 |
| 新词池 | 学习池中 **本词库无 review_state 记录** 且 **未在其他词库学过** | `db.new_word_pool` / `new_word_count` | 新词唯一来源 |
| 复习池 | 学习池中 有复习记录、`mastered=0`、`due_date ≤ 今天` | `db.due_words` | 到期复习 |
| 回访池 | `last_review ≤ 今天-21`（含已掌握），按最久未见排序 | `db.stale_words` | 老词抽查 |
| 生词本池 | `review_state.collected=1` | `db.collected_spell_words` | 睡前顽固词、生词本拼写 |

### 1.1 分库规则（`db._learn_cond`）

| 词库 | 学习池范围 |
|---|---|
| 中考 `zhongkao` | 全部词（不加分层条件） |
| 专升本 `zhuanshengben` | 只在四级词表、且不在中考词表（core 层，约 1445 词） |
| 四级 `cet4` | 仅 `in_zsb_syllabus=1` 且专升本词库未收录（补齐考纲漏词） |

### 1.2 跨词库去重（`_cross_deck_learned_cond` / `_cross_deck_review_cond`）

- **新词池**：排除「同一单词已在别的词库学过」；跨库已学词单列 `cross_deck_learned`，计入 `learned_covered` 进度，不算新词，也不占每日新词配额。
- **复习池**：同一单词若多个词库都有记录，只由 `deck_id` 最小的词库负责复习，避免一个词被复习两遍。

### 1.3 准入规则（`app/core/eligibility.py`）

| 规则 | 值 | 说明 |
|---|---|---|
| 字母数下限 | **≥ 3**（`MIN_LETTERS = 3`）；**三字母词需真题频率 ≥ 10**（`SHORT_WORD_MIN_FREQ`） | 连字符、撇号不计入字母数；频率门槛是数据驱动（专升本 230 个三字母词，129 个有频率，one=228/get=151/way=122…） |
| 允许格式 | `^[A-Za-z]+([-'’][A-Za-z]+)*$` | 只允许字母片段 + 单个连字符/撇号，首尾不能是分隔符，不允许连续分隔符 |
| 全大写缩写 | 排除 | AIDS/DVD 等不进学习池（词库仍可查） |
| 黑名单 | `BLOCKED_WORDS` | this/that/they/there/because/with… 等虚词与人称代词 |
| 归一化 | NFC + 去空白 + 弯撇号→直撇号 + casefold | 仅用于判重，展示用原词形 |
| 准入分类（V2.1） | `admission()`：ELIGIBLE / LOW_PRIORITY / EXCLUDED_INVALID / EXCLUDED_TOO_SHORT / EXCLUDED_ACRONYM / EXCLUDED_ALREADY_LEARNED / EXCLUDED_DECK_RULE | 三字母通过者为 LOW_PRIORITY（可学，排在 4 字母词之后） |

**NOTE**：V2.1 起 `reason_label` 已同步新分类：`too_short`（<3 字母）与 `short_low_freq`（三字母且频率 <10）。

---

## 2. 配额系统（唯一来源：`app/core/plans.py` + `app/core/level.py`）

### 2.1 等级（仅中考/四级使用，专升本固定）

| 等级 | 累计学词门槛 | 每日新词 | 每日复习 |
|---|---|---|---|
| L1 | 0 | 5 | 10 |
| L2 | 30 | 6 | 12 |
| L3 | 70 | 8 | 15 |
| L4 | 120 | 10 | 20 |
| L5 | 180 | 12 | 25 |
| L6 | 260 | 15 | 30 |
| L7 | 360 | 18 | 40 |
| L8 | 480 | 22 | 50 |
| L9 | 620 | 26 | 60 |
| L10 | 800 | 30 | 70 |

「累计学词」= 全库 `COUNT(DISTINCT review_state.word_id)`（跨词库去重，`level.learned_count`）。

### 2.2 每轮目标（`plans.round_total`）

| 词库 | 每日新词 | 每日复习 | **每轮目标** |
|---|---|---|---|
| 专升本 | 30 | 70 | **50** |
| 中考 / 四级 | 按等级（L10 = 30/70） | 按等级 | 新词 + 复习 |

### 2.3 标准学习（`start_session(NORMAL)`）的配额计算

```
（V2.1 起唯一入口：app/core/quota.py · calculate_session_quota）
新词 = min( _nd − 今日该词库已学新词数 , 新词池剩余 )
       BOOST：新词 = min(每日剩余, 新词 + 2)      # 不会突破每日硬上限
       COOLDOWN：新词 = min(新词, 2)              # 只此一处，不再同时降难度档
复习 = round_total − 新词
```

- **今日已学新词**（`db.new_learned_today`）= 今天该词库 `is_new=1` 的答题行数，跨轮累计扣减，**不会每轮重置为 30**。
- 心流（`_flow_state`，取上一场结尾）：连续答对 ≥3 → BOOST；连续答错 ≥2 → COOLDOWN（优先）。

### 2.4 二轮（词池已全部学过）

`pool_learned_count ≥ pool_count` 时：新词 = 0，复习 = `round_total`（专升本 50 / 中考四级 100），复习卡强制拼写。

### 2.5 冲刺模式（前端指定新词量）

传入 `new_words = n`：新词 = n（≤ 新词池剩余），复习 = min(到期数, max(原复习, 2n+3))。

---

## 3. 到期复习队列 `due_words`

### 3.1 取词条件

```
deck_id = 当前词库
AND due_date ≤ 今天
AND (reps > 0 OR n > 0 OR interval_days > 0)   -- 真的学过
AND COALESCE(mastered,0) = 0                    -- 已掌握不进常规队列
+ 学习池条件（黑名单 / 分库 / 跨词库复习归属）
+ eligibility 精筛
```

### 3.2 排序公式（V2.1 分层比较）

```
R = 0.9 ^ (距上次复习天数 / max(stability, 1))     -- 可提取性，越低越可能忘
风险档 = 0 (R<0.5 高危) / 1 (0.5≤R<0.85 警戒) / 2 (R≥0.85 安全)

排序 = 风险档升序 → 真题频率降序 → 逾期天数降序 → 当日种子微扰
```

- 结果：**先看风险档，再看真题频率**；频率不再把高危词压到低危词后面（旧 `R/频率` 会倒挂）。
- 风险档阈值依据生产分布：专升本到期池 R<0.5 有 249 张，0.5~0.85 仅 52 张。

### 3.3 缓冲与剔除

1. 取 `复习配额 - 回访配额 + 20` 张做缓冲；
2. 剔除**昨天**以 `event_type='extra_practice'` 答过的词（昨天凑数、今天按原到期日又冒出来 → 用户投诉「一直出现」）；
3. 截回 `复习配额 - 回访配额`；
4. 与回访卡合并（回访在前，随后在排序阶段均匀铺开）。

---

## 4. 老词回访槽（V3，2026-12-01）

**为什么**：已掌握词被 `due_words` 排除，间隔越拉越长 → 最早学的词永远不回来。实测修复前：中考 965 个「已掌握且 30 天未看」的词、今日 70 张复习卡中 0 张来自 30 天前。

**规则**：

| 项 | 值 |
|---|---|
| 启用条件 | 标准学习 / 拼写训练，且复习配额 ≥ 10 |
| 配额 | `max(3, round(复习配额 × 15%))`（专升本 50 → 8 张；中考 100 → 12 张） |
| 候选条件 | `last_review ≤ 今天-21`，含已掌握；候选按 **风险档 → 频率 → 最久未见** 排序（V2.1） |
| 去重 | 与到期队列互斥 |
| 平衡（V2.1） | 已掌握词最多占回访配额 50%；**前 2 张固定留给最高风险到期词**，回访从第 3 张后开始铺 |
| 铺设 | 排序完成后，每隔 `⌊复习卡数 ÷ 回访卡数⌋` 张插一张 |
| 数据标记 | `session_cards.is_recall=1`；前端显示金色「回访 · 老词抽查」徽章 |
| 排程语义 | **按正式复习处理**（`_is_formal=True`）：答对正常更新 FSRS；答错 → `relearning`，`mastered` 归零，回到正常队列 |

---

## 5. 补足卡 `learned_words`（到期不足时）

### 5.1 候选条件

```
学习池 且 学过（reps/n/interval>0） 且 mastered=0
- 排除指定 id
- 若 within_days=N：只取 due_date ≤ 今天+N
- 若 skip_reviewed_days=N：
    排除 last_review ≥ 今天-(N-1)
    且 排除最近 N 天在任意会话出现过的词（session_answers.answered_at ≥ 今天-(N-1)）
```

学习侧统一 `skip_reviewed_days=3`（= 今天 + 前 2 天）。

### 5.2 排序

1. SQL 先取候选池：`last_review ASC, exam_freq DESC, id ASC`，上限 `3 × limit`；
2. 内存按 `_prio = R / freq_factor` 计算，再按 `last_review ASC, -exam_freq, 日期种子微扰(0~0.001)` 排序；
3. 截取前 limit 个。

### 5.3 两轮放宽

| 轮次 | 窗口 | 目的 |
|---|---|---|
| 第一轮 | 未来 7 天内到期 | 不把两个月后的词提前拉来 |
| 第二轮 | 全部已学未掌握 | 到期池枯竭时仍凑满本轮（如中考多为已掌握词） |

两轮都排除近 3 天出现过的词 → 实现「同一批词不会连续几天原样出现」。

---

## 6. 新词分层抽取 `new_words_tiered`

### 6.1 难度档（0~3）

```
progress = 该词库已学 / 词库总词数
mastery  = 该词库已掌握 / 已学
acc7     = 近 7 天正确率（correct/(correct+wrong)，无数据 0.5）

score = 0.5×progress + 0.3×mastery + 0.2×acc7
acc7  = (correct + 2) / (correct + wrong + 4)     # V2.1 Beta 先验，防小样本跳档
档位  = 0 (<0.25) / 1 (<0.5) / 2 (<0.75) / 3 (≥0.75)

心流修正：BOOST +1 档（上限 3）；COOLDOWN 只减量、不再降档（V2.1 去双重惩罚）
```

### 6.2 分层比例（`TIER_RATIO`）

| 档 | 基础 basic | 核心 core | 提高 advanced |
|---|---|---|---|
| 0 起步 | 3 | 2 | 0 |
| 1 进阶 | 2 | 2 | 1 |
| 2 攻坚 | 1 | 3 | 1 |
| 3 冲刺 | 0 | 3 | 2 |

拆分：`bb = round(n×b/total)`、`cc = round(n×c/total)`、`提高 = n − bb − cc`。

### 6.3 分层定义（`vocab_features.tier_of`）

| 层 | 定义 |
|---|---|
| basic | 与中考词表重叠 |
| core | 不在中考、在四级词表（专升本新增核心词） |
| advanced | 其余（专升本独有/偏难） |

### 6.4 层内排序与补齐

- 层内：**真题频率降序 → 词长升序 → 字母序**（先易后难、先高频）。
- 某层不足：按档位的补齐顺序跨层补（V2.1）：
  起步 基础→核心→提高 / 进阶 核心→基础→提高 / 攻坚 核心→提高→基础 / 冲刺 提高→核心→基础。
- 新词池实际取不到（准入过滤）：`plan.new_words` 改为实际数，差额用 `learned_words(未来 7 天, 排除近 3 天)` 补成复习卡，保证本轮卡数 = 配额总数。

---

## 7. 成卷排序（复习块 + 新词块）

### 7.1 复习块 `_order_review_cards`

1. 主排序：`_prio` 升序（R÷频率，越该复习越前）；
2. 次级：**有审核通过配图的词优先**（`image_manual=1` 或审核通过）；
3. 三级：当日种子扰动（同一天顺序稳定、换一天变化，防上下文猜测）；
4. **热身**：从排好序的前 8 张里挑最多 2 张「词最短 + 最熟（prio 低）+ 不同语义簇」放到最前；
5. **语义簇间隔**：形近词/同义词至少隔 5 张（贪心后移，含与热身卡的比较）；
6. 回访卡按 §4 均匀插入。

### 7.2 新词块 `_new_block_order`（V2.1）

**先按难度层分段（基础→核心→提高），层内才有图优先**；图片不再跨层。复习与新词不混搭：先复习块、后新词块。

### 7.3 昨日未完成续接

条件：标准/微学习、非闯关。
取**上一场已结束、跨天的同词库会话**里没答过的卡（最多 50 个，按原顺序），若这些词仍在今天的卡组中 → 整体提到最前。

---

## 8. 会话内答题与卡的流转

### 8.1 下一张卡的选择顺序（`next_unanswered_card`）

1. **重学队列**（`session_retry`，未消费）按 position；
2. 主卡队列中**未作答**的卡（`session_cards` 按 position）。

### 8.2 答错处理

| 场景 | 行为 |
|---|---|
| 首次答错（quality < 3） | 复制进重学队列（排本轮尾部），本轮再学一次 |
| 重学卡再答 | 无论对错都消费（不再排），防止无限循环 |
| 重学卡答对 | 累计到该词的最终结果；`session_answers` 用 UPDATE，不新增行（一词一场只计一次） |

### 8.3 客观记录

- `session_answers` 每行 = 一个词在一场会话的最终结果；
- 字段：`quality / response_time_ms / is_new / event_type / is_formal / first_try_correct / attempts / saw_answer / hints_used`；
- `event_type`：`first_learn`（新词首学）/ `formal_review`（到期正式复习）/ `extra_practice`（未到期被补进来）/ `spelling`（拼写训练）。

### 8.4 正式 vs 强化练习（是否改动 FSRS）

```
_is_formal = (无复习记录) 或 (due_date ≤ 今天) 或 (该卡是回访卡)
```

- **正式**：调用 FSRS 更新 stability / difficulty / due_date / reps / lapses，并驱动掌握状态机；
- **强化练习**：只记录本次表现，**不改** due_date/stability/difficulty/reps/lapses；答错也不降级掌握状态。

### 8.5 掌握状态机（V3，与 FSRS 分离）

| 当前 | 事件 | 下一状态 |
|---|---|---|
| 任意 | 正式复习 Again（quality<3） | `relearning` |
| `relearning` | 答对 | `learning` |
| `learning`/`consolidating` | 正式复习正确且新间隔 ≥21 天，reps≥4 且 lapses=0，且上次间隔也≥21 天 | `long_term` |
| 同上但 reps<4 或 lapses>0 | 保持/进入 `consolidating` |
| `long_term` | 正式复习 Again | `relearning` |

`mastered = 1` 当且仅当状态是 `long_term` → 退出常规到期队列；但回访槽仍会以 ≥21 天为间隔抽查。

### 8.6 睡前/晨复盘对排程的特殊处理

睡前/晨读会话中，若复习后 `due_date` 仍 ≤ 今天 → 强制推到明天（当天已练过，避免标准复习当天再出现）。

### 8.7 收录生词本

`quality < 5`（包括 1=不认识、3=模糊）→ 自动 `collected=1`，来源标记「背单词自动收录 / 拼写训练自动收录」。

---

## 9. 各会话类型规则总表

| 会话类型 | 新词 | 复习 | 取词来源与顺序 | 拼写门禁 |
|---|---|---|---|---|
| **标准学习** `normal` | §2.3 计算（今日已学扣减、降量压到 2） | round_total − 新词 | 回访槽 → 到期队列 → 补足卡 → 新词分层 | 复习卡开（拼对才能翻面） |
| **微学习** `micro` | 3 − 复习数 | min(到期, 3) | 只有到期词，不足用新词补 | 开 |
| **拼写训练（词库）** `spelling` | 0 | 20 | 回访槽 → 到期 → 已学（**不限到期窗口、不排除近 3 天**） | 关（整场都是拼写） |
| **拼写训练（生词本）** `collected` | 0 | 20（BOOST +2 / COOLDOWN ≤14） | 生词本，按优先级分排序（见 §9.1） | 关 |
| **睡前 10 分钟** `bedtime` | 0 | ≤10 | 顽固词（生词本，R 升序）→ 无顽固词时回退「高风险到期词」，`source_kind=stubborn/due_fallback`（V2.1 已接线） | 关 |
| **晨复盘** `morning` | 0 | ≤10 | 同上；无顽固词同样回退到期词，标记来源（V2.1） | 关 |
| **闯关** `campaign` | — | — | 固定专升本 core 词，按长度升序分段，第 L 关取 `start=⌊(L-1)/12×(总数-本关数)⌋` | 关 |
| **无尽** `endless` | — | — | 同上词池，第 w 波 `count=min(5+w,12)`，`offset=Σ min(5+i,12)` | 关 |
| **弱项重练** `weak` | 0 | 给定词 id | 调用方指定顺序 | 关 |

### 9.1 生词本拼写优先级分

```
逾期：+min(60, 10 + 逾期天数×4)      今天到期：+20      未到期：−min(30, 提前天数×2)
已掌握：−45
lapses：+min(30, lapses×8)            连错：+min(20, 连错×6)
stability<5：+12                      只见过 1 次：+10
真题频率：+min(10, 频率)
近期练过：今天 −60 / 3 天内 −30 / 7 天内 −12
```

排序：优先级降序 → 难度升序；最终成卷按「难度 − 12（有遗忘/连错）」升序（热身短词起步，由易到难）。

---

## 10. 为什么会出现这些现象（对应用户反馈）

| 现象 | 机制原因 | 现状 |
|---|---|---|
| 「前几天的词一直出现」 | 到期队列只看 `due_date ≤ 今天`；旧实现还会用未到期词凑满配额，第二天按原到期日又出现 | 已修：剔除昨日 `extra_practice` 词；补足卡排除近 3 天出现过的词 |
| 「最开始的单词迟迟不出现」 | `mastered=1` 被 `due_words` 永久排除 | 已修：每轮 15% 回访槽，≥21 天未见的老词（含已掌握）按最久未见优先 |
| 同一个词一轮里出现两次 | 首次答错 → 重学队列排尾 | 设计如此（仅一次重学） |
| 答对后当天不再出现 | 正式复习后 `due_date` 推到未来；补足卡又排除近 3 天 | 设计如此 |
| 背完还显示「还有新词」 | 新词池与浏览池口径不同（core 层限制、准入规则、跨词库去重） | §1 已说明；`/api/decks` 提供逐层数量可查 |
| 专升本只剩复习、没有新词 | core 池 1445 词全部学过 → `round=2` | 正常二轮：只刷复习，每轮 50 张 |

---

## 11. 参数总表

| 参数 | 值 | 位置 |
|---|---|---|
| 字母数下限 | 3（三字母需频率 ≥10） | `eligibility.MIN_LETTERS` / `SHORT_WORD_MIN_FREQ` |
| 已掌握间隔门槛 | 21 天 | `study.MASTERED_INTERVAL_DAYS` |
| 心流：连对进 BOOST | 3 | `scheduler.STREAK_FOR_BOOST` |
| 降量：连错进 COOLDOWN | 2 | `scheduler.MISTAKES_FOR_COOLDOWN` |
| 降量后新词 | 2 | `scheduler.COOLDOWN_NEW_WORDS` |
| BOOST 新词加成 | +2 | `scheduler.FLOW_BOOST_EXTRA` |
| 微学习卡数 | 3 | `scheduler.MICRO_CARDS` |
| 拼写训练卡数 | 20 | `scheduler.build_session_plan(SPELLING)` |
| 睡前/晨复盘上限 | 10 | `palace.BEDTIME_MAX / MORNING_MAX` |
| 回访槽比例 | 15%（≥3，配额<10 不启用） | `study.start_session` |
| 回访窗口 | ≥21 天未复习 | 同上 |
| 补足卡默认排除 | 近 3 天出现过 | `skip_reviewed_days=3` |
| 补足第一轮窗口 | 未来 7 天 | `within_days=7` |
| 到期队列缓冲 | +20 张 | `start_session` |
| 热身卡 | 2 张（前 8 里最短最熟） | `REVIEW_WARMUP` |
| 语义簇间隔 | 5 张 | `CLUSTER_GAP` |
| 闯关每关词数 | 5,5,6,6,6,7,7,7,8,8,8,9 | `CAMP_COUNTS` |
| 每日新词/复习（专升本） | 30 / 70，每轮 50 | `plans.DECK_PLANS` |

---

## 12. 代码索引

| 功能 | 函数 |
|---|---|
| 会话入口 | `StudyService.start_session` / `start_bedtime_session` / `start_morning_session` / `start_weak_session` / `_start_collected_spelling` |
| 配额 | `plans.daily_quotas` / `plans.round_total`、`level.level_info`、`scheduler.build_session_plan` |
| 新词 | `db.new_word_pool` / `db.new_word_count`、`study._new_words_tiered`、`study._mastery_level`、`study._split_targets` |
| 到期复习 | `db.due_words`、`db._retrievability`、`db._freq_factor` |
| 补足 | `db.learned_words`、`db.extra_practice_ids_on` |
| 回访 | `db.stale_words`、`start_session` 回访槽与铺设 |
| 排序 | `study._order_review_cards`、`_spread_clusters`、`_pick_warmup`、`_image_first`、`_image_ids` |
| 续接 | `db.last_unfinished_cards`、`study._card_still_pending`、`resume_session` |
| 答题 | `StudyService.answer`、`db.requeue_card`、`db.next_unanswered_card`、`db.update_answer` |
| 准入 | `eligibility.classify / is_eligible / filter_eligible / admission` |
| 统一配额 | `quota.calculate_session_quota` |
| 质量指标 | `selection_metrics.selection_quality`、`db.explain_candidate` |
| 候选解释 API | `GET /api/decks/{deck_key}/why?word=…` |
| 分库与去重 | `db._learn_cond`、`_core_only_cond`、`_zsb_syllabus_cond`、`_cross_deck_learned_cond`、`_cross_deck_review_cond` |

---

## 13. 已知差异与待办（如实记录）

1. ~~`eligibility.reason_label` 文案与常量不一致~~ → V2.1 起常量改为 3 + 三字母频率门槛，文案已同步。
2. ~~`palace.bedtime_fallback_words` 未接线~~ → V2.1 已接线（ bedtime / morning 都回退到期词，来源标记区分）。
3. 拼写训练（词库）补足时**不排除近 3 天**：属于用户主动发起的练习，可能当天重复出现，这是刻意设计。
4. 当前生产库快照（2026-12-03）：全局已学 3677（L10）；中考 pool 2140 / 新词 273 / 到期 28 / 每轮 100；专升本 pool 1445 / 新词 0（二轮）/ 到期 43 / 每轮 50；四级 pool 1001 / 新词 980 / 到期 2 / 每轮 100。

---

## 14. V2.1 更新日志（2026-12-05）

| # | 变更 | 依据 | 影响 |
|---|---|---|---|
| 1 | 新增 `app/core/quota.py`，配额/心流唯一入口 | 审计发现 BOOST/COOLDOWN 在 scheduler、level、study 三处重复生效 | 配额可单测、可解释；`plan.quota` 全量下发 |
| 2 | 复习排序改「风险档 → 频率 → 逾期 → 扰动」 | 旧 `R/频率` 允许高频低危词压过高危词（频率最多加成 50%） | 高危词不再被频率倒挂 |
| 3 | 热身只从非高危卡选 | 旧热身可把 R<0.5 的高危词挤后 | 队首出现高危词时不做热身 |
| 4 | 语义簇最多后移 3 次 | 贪心间隔可能无限延迟同簇高危词 | 有上限，防饿死 |
| 5 | 三字母词数据驱动准入（频率≥10） | 旧 MIN_LETTERS=4 把 one/get/way/day 永久排除 | 129 个有真实频率的三字母词可进入（LOW_PRIORITY） |
| 6 | 新词图片优先限制在难度层内 | 旧 `_image_first` 作用于整块新词 | 高难度有图词不再顶掉低难度词 |
| 7 | 分层补齐顺序随档位变化 | 固定 基础→核心→提高 不适应冲刺期 | 冲刺阶段优先提高层 |
| 8 | acc7 加 Beta(2,2) 平滑 | 少量答题导致难度档剧烈跳变 | 小样本更稳 |
| 9 | 回访按风险排序 + 已掌握≤50% + 前 2 张留给到期 | 回访可能挤占高风险复习 | 回访不再无条件优先 |
| 10 | 睡前/晨读回退接线 | 回退函数存在但未调用 | 无顽固词时清到期词，来源标记 |
| 11 | 生词本自动退出 | 旧逻辑只进不出 | 长期掌握 + 正式答对 → `collected=0`；收录原因细分 |
| 12 | 选择原因落库 | P2 可观测性 | `session_cards.reason`（JSON 数组）+ `study_sessions.rule_version`；卡片 payload 带 `selection_reason` |
| 13 | 质量指标 API | P2 | `/api/stats/selection_quality`：首答正确率、1/3/7 天重复率、7/21 天保持率（带样本量与 insufficient）、覆盖率、重学比例、生词本占比 |
| 14 | 候选解释 API | P2 | `GET /api/decks/{deck}/why?word=`：逐层判定（存在/准入/分库/跨库/已学/到期/掌握/结论） |
| 15 | 离线对照模拟 | 验收要求 | `scripts/simulate_v21_scenarios.py`（12 场景）→ `artifacts/v21-sim/simulation.{json,md}`；只比较排序/配额，不声称验证学习效果 |
| 16 | 生词本收录阈值修正 | 生产实测 collected/learned=70%，`quality<5` 把「正常想起(4)」也收录 | 改为 `quality ≤ 3`（忘记/很费力/拼错）；历史记录不删除，随退出机制自然回落 |
| 17 | 候选批量审计 | P2 | `db.audit_candidates` + `GET /api/decks/{deck}/candidates`：按排除原因分桶计数，且 `NEW_CANDIDATE == new_word_count` 不变量 |
| 18 | 阈值可配置 | P1 | `db.RISK_BAND_HIGH/SAFE` 类常量；三字母门槛 `SHORT_WORD_MIN_FREQ` |
| 19 | 宽口径保持率 | 数据样本 | `/api/stats/selection_quality` 同时返回 strict（仅 formal_review）与 broad（任意历史）两套 7/21 天保持率 |

### 14.1 参数新增

| 参数 | 值 | 位置 |
|---|---|---|
| 风险档阈值 | 0.5 / 0.85 | `db._risk_band` |
| 三字母频率门槛 | 10 | `eligibility.SHORT_WORD_MIN_FREQ` |
| 簇最大后移 | 3 | `study.CLUSTER_MAX_DEFER` |
| Beta 先验 | α=β=2 | `study._mastery_level` |
| 回访已掌握上限 | 50% | `study.start_session` |
| 配额规则版本 | 2.1 | `quota.QUOTA_RULE_VERSION` |

### 14.2 已在测试中锁定的行为

`tests/test_v21_engine.py`（12 项）：新词跨轮扣减、每轮总量、COOLDOWN 单点生效、BOOST 不破日上限、风险档压频率、图片不跨层、回访已掌握占比、睡前回退、生词本退出、选择原因落库、指标样本保护、三字母准入。

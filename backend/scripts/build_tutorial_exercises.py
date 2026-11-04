# -*- coding: utf-8 -*-
"""生成 20 篇语法教程的随堂练习题库（借鉴 LetMeEnglish 填空 + British Council 选择题）。
用法: python scripts/build_tutorial_exercises.py  → 覆盖 app/data/grammar_tutorial_exercises.json
"""
import json
from pathlib import Path

OUT = Path.cwd() / "backend" / "app" / "data" / "grammar_tutorial_exercises.json"


def C(tid, no, stem, answer, explanation, hint=None, options=None, accept=None, link=None, diff=1):
    """choice 题：options 为 ["A. …", ...]，answer 为字母；fill 题：answer 为规范答案，accept 为容错。"""
    q = {"tutorial_id": tid, "no": no, "type": "choice" if options else "fill",
         "stem": stem, "answer": answer, "explanation": explanation,
         "hint": hint or "", "link_category": link}
    if options:
        q["options"] = options
    if accept:
        q["accept"] = accept
    q["difficulty"] = diff
    return q


EX = []

# ---------- 1 词类与句子成分 ----------
L = None  # 无对应语法考点分类
EX += [
    C(1, 1, "He quickly opened the door. 句中 quickly 是什么词性？", "C",
      "quickly 以 -ly 结尾，修饰动词 opened，表示“快速地”，是副词。",
      "修饰动词/形容词、常以 -ly 结尾的词是副词。",
      ["A. 名词", "B. 动词", "C. 副词", "D. 形容词"], link=L),
    C(1, 2, "a cute dog 中 cute 修饰 dog，它是什么词性？", "A",
      "cute（可爱的）给名词 dog“化妆”，回答“什么样的”，是形容词。",
      "形容词 = 给名词“化妆”，回答“什么样的”。",
      ["A. 形容词", "B. 副词", "C. 名词", "D. 介词"], link=L),
    C(1, 3, "The book is on the desk. 中 on 是什么词性？", "B",
      "on 表示位置“在……上面”，是表示位置关系的“小桥”——介词。",
      "介词 = 表示位置/时间的“小桥”（on, in, at…）。",
      ["A. 连词", "B. 介词", "C. 冠词", "D. 代词"], link=L),
    C(1, 4, "I like tea and coffee. 中 and 连接两个名词，它的词性是？", "A",
      "and 像“胶水”一样把 tea 和 coffee 粘起来，是连词。",
      "连词 = “胶水”，把词或句子粘起来（and, but, or…）。",
      ["A. 连词", "B. 介词", "C. 副词", "D. 感叹词"], link=L),
]

# ---------- 2 句子种类 ----------
EX += [
    C(2, 1, "What a nice day! 按用途分，它是什么句子？", "C",
      "以 What 开头、句末感叹号、表达强烈情绪，是感叹句。",
      "感叹句两种套路：What + 名词短语；How + 形容词/副词。",
      ["A. 陈述句", "B. 疑问句", "C. 感叹句", "D. 祈使句"], link=L),
    C(2, 2, "Open the door, please. 按用途分，它是什么句子？", "D",
      "以动词原形 open 开头，表示请求/命令，是祈使句。",
      "祈使句 = 动词原形开头，否定用 Don't。",
      ["A. 陈述句", "B. 疑问句", "C. 感叹句", "D. 祈使句"], link=L),
    C(2, 3, "I know that he is right. 按结构分，它是什么句子？", "C",
      "主句 I know + that 引导的从句 he is right，是复合句。",
      "复合句 = 主句 + 从句。",
      ["A. 简单句", "B. 并列句", "C. 复合句", "D. 祈使句"], link=L),
    C(2, 4, "You are tired, ____?（反意疑问句）", "A",
      "前肯后否：前面是肯定 You are tired，后面用否定 aren't you。",
      "反意疑问句：前肯后否，前否后肯。",
      ["A. aren't you", "B. are you", "C. don't you", "D. didn't you"], link=L),
    C(2, 5, "感叹句套路：What + 名词短语；How + ____。", "D",
      "How 后面接形容词或副词：How beautiful the girl is!",
      "What + 名词；How + 形容词/副词。",
      ["A. 名词", "B. 动词", "C. 介词", "D. 形容词/副词"], link=L),
]

# ---------- 3 名词 ----------
LK3 = "词法·名词"
EX += [
    C(3, 1, "下列哪个是不可数名词？", "B",
      "advice（建议）永远不加 s，也不能用 a/an；book/apple/student 都可数。",
      "常考不可数名词：advice, information, news, furniture, homework, money…",
      ["A. book", "B. advice", "C. apple", "D. student"], link=LK3),
    C(3, 2, "The news ____ good.", "A",
      "news 看起来像复数，其实是不可数名词，谓语用单数 is。",
      "news（新闻）是不可数名词：The news is good.",
      ["A. is", "B. are", "C. be", "D. am"], link=LK3),
    C(3, 3, "knife 变复数正确的是？", "B",
      "以 f/fe 结尾的名词变复数要把 f/fe 变成 ves：knife → knives。",
      "f/fe 结尾变 ves：knife→knives, leaf→leaves。",
      ["A. knifes", "B. knives", "C. knive", "D. knivs"], link=LK3),
    C(3, 4, "two ____ of milk（两瓶牛奶）", "B",
      "不可数名词 milk 要数时用量词 bottle：两瓶 = two bottles of milk。",
      "不可数名词 + 量词：a bottle of / two bottles of。",
      ["A. bottle", "B. bottles", "C. bottes", "D. bottels"], link=LK3),
    C(3, 5, "the ____ books（学生们的书）", "C",
      "以 s 结尾的复数名词 students，所有格只加撇号：the students' books。",
      "复数名词以 s 结尾，所有格只加 '。",
      ["A. student's", "B. students's", "C. students'", "D. student'"], link=LK3),
]

# ---------- 4 代词 ----------
LK4 = "词法·代词"
EX += [
    C(4, 1, "This book is ____.（这本书是我的）", "B",
      "后面不接名词，独立使用，用名词性物主代词 mine。",
      "形代加名词（my book），名代自己站（mine）。",
      ["A. my", "B. mine", "C. me", "D. myself"], link=LK4),
    C(4, 2, "She cooked the dinner ____.（她自己做的）", "C",
      "动作回到主语自己身上，用反身代词 herself。",
      "反身代词：myself, yourself, herself…",
      ["A. she", "B. her", "C. herself", "D. hers"], link=LK4),
    C(4, 3, "____ is raining outside.", "A",
      "指天气用 it，这是 it 的万能用法之一。",
      "it 指天气/时间/距离：It is raining.",
      ["A. It", "B. He", "C. She", "D. This"], link=LK4),
    C(4, 4, "Do you have ____ questions?", "B",
      "疑问句中用 any；some 用于肯定句。",
      "some 肯定用，any 否定/疑问用。",
      ["A. some", "B. any", "C. no", "D. much"], link=LK4),
    C(4, 5, "I can do it ____.（我自己）", "A",
      "主语 I 的“自己”是 myself。",
      "I→myself, you→yourself, he→himself…",
      ["A. myself", "B. my", "C. me", "D. mine"], link=LK4),
]

# ---------- 5 形容词与副词 ----------
LK5 = "词法·形副"
EX += [
    C(5, 1, "He drives ____.（他开车很细心）", "B",
      "修饰动词 drives 用副词 carefully；careful 是形容词。",
      "形容词修饰名词，副词修饰动词/形容词。",
      ["A. careful", "B. carefully", "C. more careful", "D. carefulness"], link=LK5),
    C(5, 2, "bad 的比较级是？", "B",
      "bad/badly → worse → worst（不规则变化，必背）。",
      "好 better best，坏 worse worst。",
      ["A. baddder", "B. worse", "C. worser", "D. more bad"], link=LK5),
    C(5, 3, "She is ____ student of all.", "A",
      "三者及以上、带 of all 范围，用最高级：the most careful。",
      "最高级 = the + -est / the most + 范围。",
      ["A. the most careful", "B. more careful", "C. most careful", "D. careful"], link=LK5),
    C(5, 4, "The more you practice, ____ you get.", "B",
      "the + 比较级，the + 比较级 = 越……越……",
      "越练越好：The more…, the better…",
      ["A. the good", "B. the better", "C. better", "D. the best"], link=LK5),
    C(5, 5, "I can hardly hear you. 句中 hardly 的意思是？", "C",
      "hardly 是副词“几乎不”，与 hard（努力地）意思完全不同。",
      "hard（努力地）/ hardly（几乎不），考试高频易混。",
      ["A. 努力地", "B. 艰难地", "C. 几乎不", "D. 最近"], link=LK5),
]

# ---------- 6 冠词与数词 ----------
LK6 = "词法·冠数"
EX += [
    C(6, 1, "I waited for ____ hour.", "B",
      "hour 以元音音素 /aʊ/ 开头，用 an——看发音不看字母。",
      "元音音素用 an：an hour；辅音音素用 a：a university。",
      ["A. a", "B. an", "C. the", "D. /"], link=LK6),
    C(6, 2, "He studies at ____ university.", "A",
      "university 发音以辅音 /j/ 开头，用 a。",
      "an 的陷阱：看发音不看字母。",
      ["A. a", "B. an", "C. the", "D. /"], link=LK6),
    C(6, 3, "He plays ____ basketball after class.", "D",
      "球类运动前不加冠词（零冠词）。",
      "球类、三餐、学科、by+交通工具 前不加 the。",
      ["A. the", "B. a", "C. an", "D. /"], link=LK6),
    C(6, 4, "There are three ____ students in our school.", "A",
      "hundred 前有具体数字 three 时不加 s：three hundred students。",
      "有具体数字不加 s；表“成百上千”加 s：hundreds of。",
      ["A. hundred", "B. hundreds", "C. hundred of", "D. hundreds of"], link=LK6),
    C(6, 5, "分数 2/3 的英文是 two ____.", "D",
      "分子基数词 two，分母序数词 third，分子大于 1 分母加 s：two thirds。",
      "分数：分子基数词，分母序数词，分子>1 分母加 s。",
      ["A. third", "B. three", "C. threes", "D. thirds"], link=LK6),
]

# ---------- 7 介词与连词 ----------
LK7 = "词法·介连"
EX += [
    C(7, 1, "We have a meeting ____ Monday.", "B",
      "具体某天用 on：on Monday / on May 1st。",
      "时间介词口诀：at 点，on 天，in 月年季节。",
      ["A. at", "B. on", "C. in", "D. by"], link=LK7),
    C(7, 2, "I am good at ____.", "B",
      "介词 at 后接动词用 -ing 形式（介词 + 动名词）。",
      "介词后接 doing：be good at swimming。",
      ["A. swim", "B. swimming", "C. to swim", "D. swam"], link=LK7),
    C(7, 3, "He was late ____ the rain.", "B",
      "the rain 是名词，用介词短语 because of；because 后接句子。",
      "because of + 名词；because + 句子。",
      ["A. because", "B. because of", "C. so", "D. although"], link=LK7),
    C(7, 4, "I look forward to ____ you.", "B",
      "look forward to 里的 to 是介词，后面接 doing：seeing。",
      "坑：look forward to 的 to 是介词，后接 doing。",
      ["A. see", "B. seeing", "C. saw", "D. seen"], link=LK7),
]

# ---------- 8 动词分类与五大句型 ----------
LK8 = "动词·情态动词"
EX += [
    C(8, 1, "The soup ____ good.", "A",
      "taste 是感官系动词，后接形容词 good（不是副词 well）。",
      "感官系动词后接形容词：The soup tastes good.",
      ["A. tastes", "B. taste", "C. is tasted", "D. tasting"], link=LK8),
    C(8, 2, "He ____ swim.", "B",
      "情态动词 can 后接动词原形，无人称和数的变化。",
      "情态动词后接动词原形：can / must / may。",
      ["A. cans", "B. can", "C. is can", "D. can to"], link=LK8),
    C(8, 3, "He gave me a book. 属于哪种基本句型？", "C",
      "gave 后面有双宾语：me（间接宾语）+ a book（直接宾语），主谓双宾。",
      "五大句型：主谓 / 主谓宾 / 主系表 / 主谓双宾 / 主谓宾补。",
      ["A. 主谓", "B. 主谓宾", "C. 主谓双宾", "D. 主系表"], link=LK8),
    C(8, 4, "She looks ____.", "A",
      "looks 是感官系动词，后接形容词 happy（不是 happily）。",
      "感官系动词（look/sound/smell/taste/feel）后接形容词。",
      ["A. happy", "B. happily", "C. happiness", "D. happyly"], link=LK8),
    C(8, 5, "You must ____ your homework.（情态动词后接什么）", "A",
      "情态动词 must 后接动词原形 finish。",
      "情态动词后一律用动词原形。",
      ["A. finish", "B. finishes", "C. finished", "D. finishing"], link=LK8),
]

# ---------- 9 时态（上） ----------
LK9 = "动词·时态"
EX += [
    C(9, 1, "She ____ to school by bus every day.", "B",
      "every day 表示习惯，一般现在时；主语 She 三单，动词加 s：goes。",
      "一般现在时三单加 s，标志词：every day, always, often…",
      ["A. go", "B. goes", "C. going", "D. went"], link=LK9),
    C(9, 2, "Look! The kids ____.", "C",
      "Look! 提示正在发生，用现在进行时：are playing。",
      "进行时标志词：now, Look!, Listen!, at the moment。",
      ["A. play", "B. plays", "C. are playing", "D. played"], link=LK9),
    C(9, 3, "I ____ TV last night.", "C",
      "last night 表示过去，用一般过去时：watched。",
      "过去时标志词：yesterday, last week, ago, just now。",
      ["A. watch", "B. watches", "C. watched", "D. am watching"], link=LK9),
    C(9, 4, "下列哪个动词不能用进行时？", "A",
      "know 是状态动词（表“知道”这一状态），不能说 I am knowing him。",
      "状态动词不用进行时：know, love, want, like, belong。",
      ["A. know", "B. run", "C. read", "D. sing"], link=LK9),
    C(9, 5, "We ____ leaving tomorrow.（移动动词进行时表将来）", "C",
      "leave 是移动动词，用进行时表计划好的将来：are leaving。",
      "go/come/leave/arrive 用进行时表将来。",
      ["A. will be", "B. is", "C. are", "D. was"], link=LK9),
]

# ---------- 10 时态（下） ----------
LK10 = "动词·时态"
EX += [
    C(10, 1, "She has ____ to Beijing twice.", "B",
      "“去过某地（人已回）”用 have been to；twice 常与现在完成时连用。",
      "have been to（去过已回）vs have gone to（去了未回）。",
      ["A. gone", "B. been", "C. went", "D. go"], link=LK10),
    C(10, 2, "“他去了上海（人还没回来）”应选？", "B",
      "表示“去了未回”用 have gone to。",
      "gone to = 去了未回；been to = 去过已回。",
      ["A. He has been to Shanghai.", "B. He has gone to Shanghai.", "C. He went to Shanghai yesterday.", "D. He goes to Shanghai."], link=LK10),
    C(10, 3, "By the time I got there, he ____.", "B",
      "by the time + 过去时，主句用过去完成时 had done（过去的过去）。",
      "过去完成时搭配：by the time / before / after + 过去时。",
      ["A. left", "B. had left", "C. has left", "D. leaves"], link=LK10),
    C(10, 4, "If it rains tomorrow, we ____ stay home.", "A",
      "主将从现：if 从句用一般现在时，主句用将来时 will stay。",
      "将来时间/条件状语从句：主句将来，从句一般现在。",
      ["A. will", "B. would", "C. stayed", "D. have stayed"], link=LK10),
    C(10, 5, "It is three years since I ____ her.", "A",
      "固定句型：It's + 时间段 + since + 一般过去时，用 met。",
      "It's + 时间 + since + 过去式。",
      ["A. met", "B. meet", "C. have met", "D. had met"], link=LK10),
]

# ---------- 11 被动语态 ----------
LK11 = "动词·语态"
EX += [
    C(11, 1, "The bridge ____ in 2000.", "B",
      "桥是“被建造”，in 2000 表过去：was built。",
      "被动公式：be + 过去分词，be 随时态变化。",
      ["A. built", "B. was built", "C. is built", "D. build"], link=LK11),
    C(11, 2, "The work must ____ today.", "B",
      "含情态动词的被动：情态动词 + be + done = must be finished。",
      "情态动词被动：must/can + be + done。",
      ["A. finish", "B. be finished", "C. finished", "D. be finish"], link=LK11),
    C(11, 3, "The accident ____ yesterday.", "B",
      "happen 是不及物动词，没有被动语态：只能说 happened。",
      "不及物动词无被动：happen, appear, disappear, die。",
      ["A. was happened", "B. happened", "C. was happen", "D. is happened"], link=LK11),
    C(11, 4, "He was made ____ work.", "A",
      "make sb do 变被动时 do 要还原为 to do：was made to work。",
      "see/hear/make sb do → 被动时 do 变 to do。",
      ["A. to", "B. /", "C. for", "D. with"], link=LK11),
    C(11, 5, "English ____ in many countries.", "C",
      "英语“被说”，一般现在时被动：is spoken；执行者不明可不带 by。",
      "被动 be + done：is spoken = 被说。",
      ["A. speaks", "B. is speaking", "C. is spoken", "D. spoke"], link=LK11),
]

# ---------- 12 非谓语动词 ----------
LK12 = "动词·非谓语"
EX += [
    C(12, 1, "I want ____ English.", "B",
      "want 后接不定式：want to do。",
      "want/decide/hope/plan 接 to do。",
      ["A. learn", "B. to learn", "C. learning", "D. learned"], link=LK12),
    C(12, 2, "Would you mind ____ the window?", "C",
      "mind 后接 doing：mind opening。",
      "enjoy/finish/mind/practice/suggest 接 doing。",
      ["A. open", "B. to open", "C. opening", "D. opened"], link=LK12),
    C(12, 3, "I remember ____ the door, but now it's open.", "A",
      "“记得做过某事”用 remember doing：记得锁过门。",
      "remember doing = 记得做过；remember to do = 记得要去做。",
      ["A. locking", "B. to lock", "C. lock", "D. locked"], link=LK12),
    C(12, 4, "the ____ window（破窗户）", "B",
      "窗户是“被打破的”，用过去分词 broken 做定语表被动/完成。",
      "分词做定语：doing 表主动/进行，done 表被动/完成。",
      ["A. breaking", "B. broken", "C. break", "D. broke"], link=LK12),
    C(12, 5, "Seeing the police, he ran away. 中 Seeing 表示？", "A",
      "see 与主语 he 是主动关系，用 doing 做状语：看到警察（主动看到）。",
      "分词做状语：与主语主动用 doing，被动用 done。",
      ["A. 主动（他看到警察）", "B. 被动（他被看到）", "C. 表目的", "D. 表结果"], link=LK12),
]

# ---------- 13 主谓一致 ----------
LK13 = "动词·主谓一致"
EX += [
    C(13, 1, "Either you or he ____ wrong.", "A",
      "就近原则：either…or… 谓语跟最近的主语 he，用单数 is。",
      "就近：either…or…, neither…nor…, not only…but also…, there be。",
      ["A. is", "B. are", "C. am", "D. be"], link=LK13),
    C(13, 2, "The teacher with his students ____ in the classroom.", "A",
      "就远原则：with 后面不是主语，谓语跟前面的 the teacher，用单数 is。",
      "就远：主语 + with/as well as/except + 其他 → 谓语跟前面。",
      ["A. is", "B. are", "C. were", "D. have"], link=LK13),
    C(13, 3, "Ten years ____ a long time.", "A",
      "时间/距离/金钱作主语，看作整体，谓语用单数 is。",
      "时间/金钱/度量作主语用单数。",
      ["A. is", "B. are", "C. were", "D. be"], link=LK13),
    C(13, 4, "A number of students ____ playing.", "B",
      "a number of + 复数 = “许多”，谓语用复数 are。",
      "a number of（许多）复数；the number of（数量）单数。",
      ["A. is", "B. are", "C. was", "D. am"], link=LK13),
    C(13, 5, "Neither of the answers ____ correct.", "B",
      "neither 是不定代词，作主语谓语用单数 is。",
      "everyone/somebody/nothing/each/neither 作主语用单数。",
      ["A. are", "B. is", "C. were", "D. be"], link=LK13),
]

# ---------- 14 定语从句 ----------
LK14 = "从句·定语"
EX += [
    C(14, 1, "The girl ____ is singing is my sister.", "B",
      "先行词 the girl 是人、在从句中做主语，用 who。",
      "人用 who/that，物用 which/that，that 全能王。",
      ["A. which", "B. who", "C. whom", "D. whose"], link=LK14),
    C(14, 2, "This is the best film ____ I have seen.", "B",
      "先行词被最高级 the best 修饰，只能用 that。",
      "只用 that：先行词被最高级/the only/the very 修饰，或先行词是 all/everything。",
      ["A. which", "B. that", "C. who", "D. whom"], link=LK14),
    C(14, 3, "The house, ____ we bought last year, is beautiful.", "B",
      "有逗号的非限制性定语从句，只能用 which，不能用 that。",
      "非限制性定语从句（逗号隔开）不能用 that。",
      ["A. that", "B. which", "C. who", "D. whose"], link=LK14),
    C(14, 4, "The reason ____ he was late is that he missed the bus.", "A",
      "先行词 reason，关系副词用 why：the reason why…。",
      "关系副词：when（时间）where（地点）why（原因）。",
      ["A. why", "B. which", "C. who", "D. whose"], link=LK14),
    C(14, 5, "The boy ____ father is a doctor is Tom.", "D",
      "从句中缺“谁的”作定语，用 whose：爸爸是医生的男孩。",
      "whose = 谁的，指人或物都行。",
      ["A. who", "B. which", "C. whom", "D. whose"], link=LK14),
]

# ---------- 15 名词性从句 ----------
LK15 = "从句·名词性"
EX += [
    C(15, 1, "I wonder ____ he will come.", "B",
      "表示“是否”，从句不缺成分，用 whether。",
      "whether 表“是否”，if 只能用于宾语从句。",
      ["A. that", "B. whether", "C. what", "D. which"], link=LK15),
    C(15, 2, "____ he said is true.", "B",
      "what 在从句中做宾语（“他说的内容”）；that 不做成分。",
      "what 做成分（所…的）；that 不做成分。",
      ["A. That", "B. What", "C. Which", "D. Who"], link=LK15),
    C(15, 3, "The news ____ he won surprised us.", "B",
      "news 后的从句解释其内容，是同位语从句，用 that。",
      "同位语从句：news/fact/idea/hope + that 从句。",
      ["A. which", "B. that", "C. what", "D. who"], link=LK15),
    C(15, 4, "I find ____ hard to learn English.", "B",
      "it 做形式宾语：find + it + 形容词 + to do。",
      "find/think/make + it + 形容词 + that/不定式。",
      ["A. that", "B. it", "C. this", "D. what"], link=LK15),
    C(15, 5, "It is necessary ____ we wear masks.", "A",
      "主语从句缺引导词、不缺成分，用 that。",
      "主语从句：It is + 形容词 + that 从句。",
      ["A. that", "B. what", "C. whether", "D. which"], link=LK15),
]

# ---------- 16 状语从句 ----------
LK16 = "从句·状语"
EX += [
    C(16, 1, "____ it rains, we will stay home.", "A",
      "表示“如果”，条件状语从句用 if；主将从现。",
      "条件状语从句：if / unless / as long as，主将从现。",
      ["A. If", "B. Although", "C. Because", "D. So"], link=LK16),
    C(16, 2, "You will fail ____ you work hard.", "B",
      "unless = 除非/如果不，符合句意“除非你努力”。",
      "unless = if not，考试高频。",
      ["A. if", "B. unless", "C. because", "D. when"], link=LK16),
    C(16, 3, "She is ____ kind that everyone likes her.", "B",
      "so + 形容词 + that；such + 名词 + that。",
      "so…that 接形/副；such…that 接名词。",
      ["A. such", "B. so", "C. very", "D. too"], link=LK16),
    C(16, 4, "____ he is old, he works hard.", "A",
      "表“虽然”用 although；although 不与 but 连用。",
      "although 不跟 but，但可以和 yet。",
      ["A. Although", "B. But", "C. Because", "D. So"], link=LK16),
    C(16, 5, "He didn't go to bed ____ 11 o'clock.（直到…才）", "C",
      "not…until = 直到…才：他直到 11 点才睡。",
      "not…until 固定句型。",
      ["A. when", "B. if", "C. until", "D. because"], link=LK16),
]

# ---------- 17 虚拟语气 ----------
LK17 = "句式·虚拟"
EX += [
    C(17, 1, "If I ____ you, I would study harder.", "C",
      "与现在事实相反，be 动词一律用 were：If I were you…",
      "现在虚拟：if + 过去式（be 用 were），主句 would + 原形。",
      ["A. am", "B. was", "C. were", "D. be"], link=LK17),
    C(17, 2, "If I had studied hard, I ____ passed.", "A",
      "与过去事实相反：if + had done，主句 would have done。",
      "过去虚拟：if + had done → would have done。",
      ["A. would have", "B. would", "C. will", "D. had"], link=LK17),
    C(17, 3, "I wish I ____ a bird.", "C",
      "wish 对现在虚拟，be 用 were：I wish I were a bird.",
      "wish + 过去式（be 用 were）。",
      ["A. am", "B. was", "C. were", "D. will be"], link=LK17),
    C(17, 4, "I suggest that he ____ a doctor.", "B",
      "suggest 后 that 从句用 (should) + 动词原形：see。",
      "suggest/advise/order/require/demand + that + (should) 原形。",
      ["A. sees", "B. see", "C. saw", "D. seeing"], link=LK17),
    C(17, 5, "____ I known, I would have told you.", "A",
      "虚拟条件句省略 if，把 had 提到句首：Had I known…",
      "省略 if 的倒装：Had/Were/Should 提到句首。",
      ["A. Had", "B. Have", "C. If", "D. Has"], link=LK17),
]

# ---------- 18 倒装句 ----------
LK18 = "句式·倒装"
EX += [
    C(18, 1, "Never ____ I seen such a movie.", "A",
      "否定词 never 放句首，部分倒装：助动词 + 主语，用 have。",
      "否定词（never/seldom/hardly/not）放句首 → 部分倒装。",
      ["A. have", "B. had", "C. do", "D. am"], link=LK18),
    C(18, 2, "Only in this way ____ we succeed.", "A",
      "only + 状语放句首，部分倒装：can we succeed。",
      "only + 状语放句首 → 助动词/情态 + 主语。",
      ["A. can", "B. do", "C. are", "D. were"], link=LK18),
    C(18, 3, "I like tea. So ____ he.", "A",
      "so + 助动词 + 主语，表示“他也一样”；前句 like 是实义动词，用 does。",
      "so/neither/nor + 助动词 + 主语。",
      ["A. does", "B. do", "C. is", "D. are"], link=LK18),
    C(18, 4, "Here ____ the bus.", "A",
      "地点副词 here 放句首、主语是名词，完全倒装：Here comes the bus.",
      "Here/There + 完全倒装，主语是名词时主谓调换。",
      ["A. comes", "B. come", "C. coming", "D. to come"], link=LK18),
    C(18, 5, "Only he knows the answer. 为什么不用倒装？", "B",
      "only 修饰的是主语 he（不是状语），所以不倒装。",
      "坑：only 修饰主语时不倒装。",
      ["A. 句子太短", "B. only 修饰的是主语", "C. 时态不对", "D. 没有助动词"], link=LK18),
]

# ---------- 19 强调句 ----------
LK19 = "句式·强调"
EX += [
    C(19, 1, "It was Tom ____ broke the window.", "A",
      "强调人可以用 who 或 that：It was Tom who/that…",
      "强调句公式：It is/was + 被强调部分 + that/who + 其余。",
      ["A. who", "B. which", "C. whom", "D. when"], link=LK19),
    C(19, 2, "It was in 2020 ____ we met.", "B",
      "强调时间也用 that，不用 when。",
      "强调时间/地点只能用 that，不能用 when/where。",
      ["A. when", "B. that", "C. where", "D. which"], link=LK19),
    C(19, 3, "It was not until midnight ____ he went to bed.", "B",
      "强调 not…until 结构：It was not until…that…",
      "It was not until…that… 固定强调句型。",
      ["A. when", "B. that", "C. where", "D. which"], link=LK19),
    C(19, 4, "判断一个句子是不是强调句的关键是？", "A",
      "去掉 It is/was…that 后句子依然完整，就是强调句。",
      "去掉框架句子通 = 强调句；不通 = 主语从句。",
      ["A. 去掉 It is/was…that 后句子完整", "B. 句中有 it", "C. 句中有 that", "D. 句中有 was"], link=LK19),
]

# ---------- 20 反意疑问句 ----------
LK20 = "句式·反意"
EX += [
    C(20, 1, "You are a student, ____?", "A",
      "前肯后否：前面肯定，后面用否定 aren't you。",
      "反意疑问句：前肯后否，前否后肯。",
      ["A. aren't you", "B. are you", "C. don't you", "D. didn't you"], link=LK20),
    C(20, 2, "He likes tea, ____?", "A",
      "前句是实义动词一般现在时三单，反意用 doesn't he。",
      "实义动词：一般现在时用 do/does。",
      ["A. doesn't he", "B. does he", "C. isn't he", "D. didn't he"], link=LK20),
    C(20, 3, "He never smokes, ____?", "A",
      "never 使前半句算否定，反意用肯定 does he。",
      "never/hardly/seldom 等否定词 → 后半句用肯定。",
      ["A. does he", "B. doesn't he", "C. did he", "D. is he"], link=LK20),
    C(20, 4, "Let's go, ____?", "A",
      "Let's 的反意用 shall we；其他祈使句用 will you。",
      "Let's → shall we；其他祈使 → will you。",
      ["A. shall we", "B. will you", "C. won't you", "D. do we"], link=LK20),
    C(20, 5, "I am right, ____ I?", "B",
      "I am 的反意固定用 aren't I。",
      "I am → aren't I。",
      ["A. am not", "B. aren't", "C. don't", "D. isn't"], link=LK20),
]

# ???????????? LetMeEnglish ????answer/accept ?? ASCII?
_FILL_CONV = {
    (3, 4): ("bottles", []),
    (6, 5): ("thirds", []),
    (7, 2): ("swimming", []),
    (10, 4): ("will", []),
    (13, 5): ("is", []),
    (17, 5): ("had", []),
    (18, 4): ("comes", []),
    (19, 1): ("who", ["that"]),
    (20, 3): ("does", []),
}
for _e in EX:
    _k = (_e["tutorial_id"], _e["no"])
    if _k in _FILL_CONV:
        _e["type"] = "fill"
        _e.pop("options", None)
        _e["answer"], _acc = _FILL_CONV[_k]
        if _acc:
            _e["accept"] = _acc


data = {"exercises": EX}
OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
print("written:", OUT, "total:", len(EX))
from collections import Counter
print("per tutorial:", dict(sorted(Counter(q["tutorial_id"] for q in EX).items())))

# -*- coding: utf-8 -*-
"""语法速查 Grammar Reference（借鉴 British Council Grammar Reference：一屏一规则 + 迷你例句 + 常见错误）。"""
import json
from pathlib import Path

P = Path(__file__).resolve().parent.parent / "backend" / "app" / "data" / "grammar_reference.json"

def item(topic, title, rule, formula, examples, wrong, right, why):
    return {"topic": topic, "title": title, "rule": rule, "formula": formula,
            "examples": [{"en": a, "cn": b} for a, b in examples],
            "mistake": {"wrong": wrong, "right": right, "why": why}}

ITEMS = []

# ---- 时态 ----
ITEMS += [
 item("时态","一般现在时的三单","主语是 he/she/it 或单数名词时，动词加 -s/-es；be 用 is，have 用 has。",
  "主语三单 → 动词 + s/es（have→has, be→is）",
  [("She works in a bank.","她在银行工作。"),("He has a new phone.","他有一部新手机。")],
  "He work in a bank.","He works in a bank.","三单动词要加 s。"),
 item("时态","现在进行时","表示此刻正在发生：am/is/are + doing。",
  "am/is/are + 动词ing",
  [("Look! It is raining.","看！正在下雨。"),("They are playing football now.","他们现在正在踢足球。")],
  "She is read a book.","She is reading a book.","be + doing 缺一不可。"),
 item("时态","一般过去时","表示过去发生的动作：规则动词加 -ed，不规则动词要背。",
  "主语 + 动词过去式（did）",
  [("I visited my grandparents last week.","上周我看了祖父母。"),("She went to Hangzhou yesterday.","她昨天去了杭州。")],
  "I go to school yesterday.","I went to school yesterday.","yesterday 用过去式 went。"),
 item("时态","现在完成时","过去发生、对现在有影响或持续到现在：have/has + 过去分词。",
  "have/has + 过去分词（信号词：already, yet, just, since, for）",
  [("I have finished my homework.","我已经做完作业了。"),("She has lived here for 5 years.","她住这里 5 年了。")],
  "I have went to Beijing.","I have been to Beijing.","现在完成用过去分词，不是过去式。"),
 item("时态","will 与 be going to","will 表临时决定/预测；be going to 表计划/有迹象的预测。",
  "will + 原形 · be going to + 原形",
  [("I will call you later.","我待会给你打电话。"),("It is going to rain.","要下雨了。")],
  "I will calling you.","I will call you.","will 后接原形。"),
 item("时态","过去完成时","过去的过去：在某个过去动作之前已完成。",
  "had + 过去分词（常与 by the time / before 连用）",
  [("The train had left before we arrived.","我们到达前火车已经开走了。"),("By 8 o'clock he had finished.","到 8 点他已经完成了。")],
  "The train had leave before we arrived.","The train had left before we arrived.","had 后接过去分词。"),
]
# ---- 情态动词 ----
ITEMS += [
 item("情态动词","情态动词 + 原形","can/could/may/must/should 等后永远接动词原形，没有人称变化。",
  "情态动词 + 动词原形",
  [("She can swim.","她会游泳。"),("You should drink more water.","你应该多喝水。")],
  "He can plays basketball.","He can play basketball.","情态动词后接原形。"),
 item("情态动词","mustn't 禁止 vs don't have to 不必","mustn't 绝对不能做；don't have to 可做可不做。",
  "mustn't = 禁止 · don't have to = 不必",
  [("You mustn't smoke here.","这里禁止吸烟。"),("You don't have to bring anything.","你什么都不用带。")],
  "You mustn't finish it today; you can do it tomorrow.","You don't have to finish it today.","不必≠禁止。"),
 item("情态动词","情态动词表推测","must 一定、can't 不可能、may/might 可能；对过去用 must have done。",
  "must / can't / may + 原形 · must have done（过去）",
  [("He must be at home now.","他现在一定在家。"),("She can't be tired.","她不可能累。")],
  "He must be at home now? 他一定在家吗？","表推测不是疑问，直接陈述即可。","推测句是陈述语气。"),
 item("情态动词","had better 最好","had better + 原形，否定 had better not。",
  "had better (not) + 原形",
  [("You had better take an umbrella.","你最好带把伞。"),("We had better not be late.","我们最好不要迟到。")],
  "You had better to take an umbrella.","You had better take an umbrella.","had better 后接原形。"),
]

# ---- 条件句 / 虚拟 ----
ITEMS += [
 item("条件句","第一条件句","真实可能发生：if + 一般现在，主句 will + 原形。",
  "If + 现在时, will + 原形",
  [("If it rains, we will stay home.","如果下雨，我们就待在家。"),("If you study hard, you will pass.","努力学习就能通过。")],
  "If it will rain, we will stay home.","If it rains, we will stay home.","从句用现在时表将来。"),
 item("条件句","第二条件句","与现在事实相反：if + 过去式，主句 would + 原形，be 用 were。",
  "If + 过去式, would + 原形",
  [("If I were you, I would try again.","如果我是你，我会再试一次。"),("If he had time, he would travel.","他要有时间就会去旅行。")],
  "If I was you, I would try again.","If I were you, I would try again.","虚拟语气 be 用 were。"),
 item("条件句","第三条件句","与过去事实相反（后悔）：if + had done，主句 would have done。",
  "If + had + 过去分词, would have + 过去分词",
  [("If I had studied harder, I would have passed.","我当时再努力点就通过了。"),("If she had come, we would have been happy.","她当时来了就好了。")],
  "If I studied harder, I would pass.","If I had studied harder, I would have passed.","过去的虚拟要用 had done。"),
 item("虚拟语气","wish 虚拟","wish + 过去式（现在愿望）、wish + had done（过去遗憾）、wish + would（将来希望）。",
  "wish + 过去式 / had done / would",
  [("I wish I were taller.","我希望自己再高点。"),("I wish I had studied English earlier.","真希望我早点学英语。")],
  "I wish I am taller.","I wish I were taller.","wish 后接虚拟过去式。"),
]
# ---- 语态 ----
ITEMS += [
 item("语态","被动语态","动作承受者作主语：be + 过去分词；时态体现在 be 上。",
  "be（各时态）+ 过去分词",
  [("The bridge was built in 2020.","这座桥建于 2020 年。"),("English is spoken all over the world.","全世界都说英语。")],
  "The window was break by Tom.","The window was broken by Tom.","被动用过去分词。"),
 item("语态","情态动词被动","情态动词 + be + 过去分词。",
  "情态动词 + be + done",
  [("The work must be finished today.","这工作今天必须完成。"),("The room can be cleaned now.","房间现在可以打扫了。")],
  "The work must be finish today.","The work must be finished today.","情态被动：be + done。"),
 item("语态","get 型被动与系表","get + done 表突然/意外；be + done 强调状态或动作。",
  "get/become + 过去分词",
  [("He got hurt in the game.","他在比赛中受伤了。"),("She was surprised at the news.","她对这个消息很惊讶。")],
  "He was hurt in the game yesterday. (表动作)","He got hurt in the game yesterday.","突然受伤常用 get hurt。"),
]
# ---- 非谓语 ----
ITEMS += [
 item("非谓语","to do vs doing 作宾语","enjoy/finish/practice + doing；want/decide/hope + to do。",
  "enjoy/finish + doing · want/decide + to do",
  [("I enjoy reading books.","我喜欢读书。"),("She decided to study abroad.","她决定出国留学。")],
  "I enjoy to read books.","I enjoy reading books.","enjoy 后接 doing。"),
 item("非谓语","感官动词 + 原形/doing","see/watch/hear + sb do（全过程）或 sb doing（正在发生）。",
  "see/hear/watch + sb do / doing",
  [("I saw him cross the street.","我看见他过了马路。"),("I heard her singing in the room.","我听见她在房间里唱歌。")],
  "I saw him to cross the street.","I saw him cross the street.","感官动词后接原形。"),
 item("非谓语","不定式表目的","to do 表示目的，相当于 in order to。",
  "to do / in order to + 原形",
  [("He got up early to catch the train.","他早起去赶火车。"),("I study hard to pass the exam.","我努力学习为了通过考试。")],
  "He got up early for catch the train.","He got up early to catch the train.","目的用 to do。"),
]

# ---- 从句 ----
ITEMS += [
 item("从句","定语从句：who/which/that","先行词是人用 who/that，物用 which/that；that 可指人也可指物。",
  "人 → who/that · 物 → which/that",
  [("The girl who is singing is my sister.","正在唱歌的女孩是我妹妹。"),("The book which I bought is interesting.","我买的这本书很有趣。")],
  "The girl which is singing is my sister.","The girl who is singing is my sister.","人用 who。"),
 item("从句","时间状语从句：when/while/as","when 时间点或时间段；while 强调“在…期间”；as 一边…一边。",
  "when / while / as + 从句",
  [("When I arrived, he was sleeping.","我到的时候他正在睡觉。"),("While I was reading, she came in.","我读书时她进来了。")],
  "While I arrived, he was sleeping.","When I arrived, he was sleeping.","时间点用 when。"),
 item("从句","原因状语从句：because/since/as","because 原因最强，since/as 更委婉，放句首。",
  "because / since / as + 从句",
  [("He was late because he missed the bus.","他迟到是因为错过了公交。"),("Since you are busy, I won't disturb you.","既然你忙，我就不打扰了。")],
  "Because of he was ill, he stayed home.","Because he was ill, he stayed home.","because 接从句，because of 接名词。"),
 item("从句","结果状语从句：so...that / such...that","so + 形容词/副词 + that；such + 名词 + that。",
  "so + adj + that · such + n + that",
  [("It was so hot that we stayed inside.","太热了，我们待在室内。"),("She is such a kind girl that everyone likes her.","她这么好，大家都喜欢她。")],
  "It was such hot that we stayed inside.","It was so hot that we stayed inside.","hot 是形容词，用 so。"),
 item("从句","宾语从句的语序与连接词","宾语从句用陈述语序；that/if/疑问词引导。",
  "主句 + that/if/疑问词 + 陈述语序",
  [("I think that he is right.","我认为他是对的。"),("Do you know where she lives?","你知道她住哪吗？")],
  "Do you know where does she live?","Do you know where she lives?","宾语从句用陈述语序。"),
]
# ---- 冠词 / 代词 / 限定词 ----
ITEMS += [
 item("冠词","a/an 与 the","a/an 表泛指（第一次提到）；the 表特指（双方都知道）。",
  "泛指 a/an · 特指 the",
  [("I saw a dog. The dog was black.","我看到一条狗，那条狗是黑的。"),("The sun rises in the east.","太阳从东方升起。")],
  "I saw a dog. A dog was black.","I saw a dog. The dog was black.","第二次提到用 the。"),
 item("代词","反身代词","动作回到主语身上用 -self/-selves；by oneself = 独自。",
  "myself/yourself/himself/herself/itself/ourselves/yourselves/themselves",
  [("She taught herself English.","她自学英语。"),("I did it by myself.","我一个人做的。")],
  "She taught her English.","She taught herself English.","动作回到自己用反身代词。"),
 item("限定词","a few/a little 与 few/little","a few 几个（可数）、a little 一点（不可数）；去掉 a 表示“几乎没有”。",
  "a few/few + 可数 · a little/little + 不可数",
  [("I have a few friends here.","我在这里有几个朋友。"),("There is little water left.","水几乎没了。")],
  "I have a little friends here.","I have a few friends here.","friends 可数用 a few。"),
 item("限定词","both/either/neither","两者都 both、任一 either、都不 neither；neither/either 谓语用单数。",
  "both + 复数 · either/neither + 单数",
  [("Both answers are right.","两个答案都对。"),("Neither answer is right.","两个答案都不对。")],
  "Neither of the answers are correct.","Neither of the answers is correct.","neither 谓语用单数。"),
 item("限定词","so 与 such","so + 形容词/副词；such + 名词。",
  "so + adj/adv · such + n",
  [("The movie is so boring.","这电影真无聊。"),("It is such a boring movie.","这是一部这么无聊的电影。")],
  "It is so a boring movie.","It is such a boring movie.","such a + 形容词 + 名词。"),
]

# ---- 介词 / 连词 ----
ITEMS += [
 item("介词","时间介词 at/in/on","at + 时刻，on + 具体某天，in + 月份/季节/年份/一天中时段。",
  "at 6点 · on Monday · in 2026",
  [("I get up at seven.","我七点起床。"),("We met on Monday.","我们周一见面。"),("She was born in 2005.","她 2005 年出生。")],
  "I get up in seven.","I get up at seven.","时刻用 at。"),
 item("介词","地点介词 at/in/on","at + 小地点，in + 大范围，on + 表面/在…上。",
  "at the door · in the city · on the table",
  [("He is waiting at the door.","他在门口等。"),("They live in Hangzhou.","他们住在杭州。"),("The book is on the desk.","书在桌子上。")],
  "The book is in the desk.","The book is on the desk.","在桌面上用 on。"),
 item("介词","介词短语与动词搭配","动词后固定介词要搭配记忆：depend on, listen to, look at, be good at。",
  "depend on / listen to / be good at",
  [("It depends on the weather.","这取决于天气。"),("She is good at drawing.","她擅长画画。")],
  "She is good in drawing.","She is good at drawing.","擅长用 be good at。"),
 item("连词","并列连词 and/but/or","and 并列，but 转折，or 选择/否则。",
  "and 和 · but 但是 · or 或者/否则",
  [("I like tea and coffee.","我喜欢茶和咖啡。"),("He is young but smart.","他年轻但聪明。"),("Hurry up, or you'll be late.","快点，否则你会迟到。")],
  "He is young and smart? 他年轻但是聪明","He is young but smart.","转折用 but。"),
 item("连词","so 表结果 vs because 表原因","so 引出结果，because 引出原因；两者不能同时用。",
  "原因 because · 结果 so",
  [("It was late, so I went home.","太晚了，所以我回家了。"),("I stayed home because it rained.","因为下雨，我待在家。")],
  "Because it rained, so I stayed home.","Because it rained, I stayed home.","because 与 so 不并用。"),
]
# ---- 疑问句 / 间接引语 / 特殊句式 / 主谓一致 ----
ITEMS += [
 item("疑问句","反意疑问句","前肯后否、前否后肯；用 be/助动词/情态动词 + 人称代词。",
  "肯定句, 否定附加? · 否定句, 肯定附加?",
  [("You are a student, aren't you?","你是学生，对吗？"),("She can't swim, can she?","她不会游泳，对吗？")],
  "You are a student, are you?","You are a student, aren't you?","前肯后否。"),
 item("疑问句","间接问句","Could you tell me / Do you know + 陈述语序。",
  "Could you tell me + 陈述语序",
  [("Could you tell me where the station is?","你能告诉我车站在哪吗？"),("Do you know what time it is?","你知道现在几点吗？")],
  "Could you tell me where is the station?","Could you tell me where the station is?","间接问句用陈述语序。"),
 item("间接引语","转述三变","人称变、时态退一格、时间地点词变。",
  "said that + 宾语从句（时态退格）",
  [("He said he was busy.","他说他很忙。"),("She said she would come the next day.","她说她第二天会来。")],
  "He said me that he was busy.","He told me that he was busy.","say 不接人，接人用 tell。"),
 item("特殊句式","There be 就近原则","there be 的 be 由最近的名词单复数决定。",
  "There is/are + 名词 + 地点",
  [("There is a pen and two books on the desk.","桌上有一支笔和两本书。"),("There are many students in the hall.","大厅里有很多学生。")],
  "There have a garden behind the house.","There is a garden behind the house.","存在用 there be。"),
 item("特殊句式","感叹句","What + 名词 / How + 形容词或副词。",
  "What a/an + adj + n! · How + adj/adv!",
  [("What a beautiful girl she is!","她真漂亮啊！"),("How fast he runs!","他跑得真快啊！")],
  "How a beautiful girl she is!","What a beautiful girl she is!","有名词用 What。"),
 item("特殊句式","So/Neither 简短回应","“我也”So + 助动词 + 主语；“我也不”Neither + 助动词 + 主语。",
  "So + 助动词 + 主语 · Neither + 助动词 + 主语",
  [("I like music. So does she.","我喜欢音乐，她也喜欢。"),("I don't smoke. Neither does he.","我不抽烟，他也不抽。")],
  "I am a student. So I am.","I am a student. So am I.","“我也是”要倒装。"),
 item("主谓一致","就近/就远原则","there be 就近；not only...but also 就近；with/together with 就远（跟主语走）。",
  "A with B + 谓语跟 A · there be + 就近",
  [("The teacher with his students is in the classroom.","老师和学生们在教室里。"),("There is a book and two pens on the desk.","桌上有一支笔和两本书。")],
  "The teacher with his students are in the classroom.","The teacher with his students is in the classroom.","with 结构就远原则，谓语跟主语 teacher。"),
 item("主谓一致","主谓一致三原则","语法一致（主语单数谓语单数）、意义一致（集合名词）、就近一致（there be）。",
  "单数主语 + 单数谓语 · 复数主语 + 复数谓语",
  [("Everyone is ready.","每个人都准备好了。"),("The news is good.","这个消息是好的。")],
  "Everyone are ready.","Everyone is ready.","everyone 谓语用单数。"),
]

# 编号
for i, it in enumerate(ITEMS, 1):
    it["id"] = i
data = {"topics": sorted({it["topic"] for it in ITEMS}, key=lambda s: list({it["topic"] for it in ITEMS}).index(s)),
        "items": ITEMS}
P.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
print("reference items:", len(ITEMS))
print("topics:", data["topics"])

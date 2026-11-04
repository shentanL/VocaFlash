# -*- coding: utf-8 -*-
"""补全语法教程 21-28（借鉴 letmeenglish 主题目录 + British Council 结构）。"""
import json
from pathlib import Path

P = Path(__file__).resolve().parent.parent / "backend" / "app" / "data" / "grammar_tutorials.json"
data = json.loads(P.read_text(encoding="utf-8"))
tuts = data["tutorials"]

def sec(t, rule, examples):
    return {"t": t, "rule": rule, "examples": examples}

def ex(en, cn, hl, note):
    return {"en": en, "cn": cn, "hl": hl, "note": note}

NEW = []

NEW.append({
 "id": 21, "title": "情态动词：can/could/must/should 一网打尽", "category": "动词·情态", "level": "进阶",
 "est_minutes": 8, "tags": ["情态动词", "can", "must", "should", "mustn't"],
 "content": "1、情态动词：can/could/may/might/must/should/will/would + 动词原形，没有人称和数的变化。\nShe can swim very fast. 她游泳很快。\nHe must finish the report today. 他今天必须完成报告。\n2、can/could 表能力与许可；may/might 表正式许可或可能性。\nI can ride a bike. 我会骑自行车。\nCould I use your phone? 我可以用一下你的手机吗？\nIt may rain tomorrow. 明天可能会下雨。\n3、must 与 have to：must 是说话人自己认为必须；have to 是客观规则要求；过去只用 had to。\nI must study hard for the exam. 我必须为考试努力学习。\nWe have to wear school uniforms. 我们必须穿校服。\n4、mustn't 是禁止，don't have to 是不必——考试最爱考这组对比。\nYou mustn't smoke here. 这里禁止吸烟。\nYou don't have to bring anything. 你什么都不用带。\n5、should 表建议，had better 表最好（后接原形，否定 had better not）。\nYou should see a doctor. 你应该去看医生。\nWe had better leave now. 我们最好现在就走。\n6、情态动词表推测：must 一定，can't 不可能，may/might 可能；对过去的推测用 must have done / can't have done。\nHe must be at home now. 他现在一定在家。\nShe can't be tired; she just woke up. 她不可能累，她刚睡醒。\nThey may have missed the train. 他们可能错过了火车。\n【记】情态动词后全是原形；mustn't 禁止、don't have to 不必。\n【坑】can't 表“不可能”，不是“不可以”。\n【自测】You ____ (不必) worry. → don't have to。",
 "source": "浙江专升本考纲·情态动词 + LetMeEnglish 情态助动词专题 + VocaFlash ADHD 重写", "cefr": "B1",
 "formula": "情态动词 + 动词原形 · 客观必须 have to · 禁止 mustn't ≠ 不必 don't have to · 推测 must / can't / may",
 "sections": [
  sec("情态动词是什么：后接原形、无变化", "can/could/may/might/must/should 等后永远接动词原形；没有人称和数的变化；一句话只能有一个情态动词。", [
   ex("She can swim very fast.", "她游泳很快。", ["can swim"], "can + 原形"),
   ex("He must finish the report today.", "他今天必须完成报告。", ["must finish"], "must + 原形"),
   ex("You should drink more water.", "你应该多喝水。", ["should drink"], "should + 原形")
  ]),
  sec("can/could/may/might：能力、许可与可能性", "can 表现在能力/许可；could 表过去能力或更礼貌的请求；may/might 表正式许可或可能性。", [
   ex("I can ride a bike.", "我会骑自行车。", ["can"], "能力"),
   ex("Could I use your phone?", "我可以用一下你的手机吗？", ["Could I use"], "更礼貌"),
   ex("It may rain tomorrow.", "明天可能会下雨。", ["may rain"], "可能性")
  ]),
  sec("must 与 have to：责任来源不同", "must = 自己认为必须；have to = 外部规则要求；表示过去一律用 had to。", [
   ex("I must study hard for the exam.", "我必须为考试努力学习。（自己定的）", ["must study"], "自己要求"),
   ex("We have to wear school uniforms.", "我们必须穿校服。（学校规定）", ["have to wear"], "外部规则"),
   ex("Yesterday I had to wait for an hour.", "昨天我不得不等了一小时。", ["had to wait"], "过去用 had to")
  ]),
  sec("mustn't vs don't have to：禁止 vs 不必", "mustn't = 禁止（绝对不能做）；don't have to = 不必（可做可不做）。考试高频对比。", [
   ex("You mustn't smoke here.", "这里禁止吸烟。", ["mustn't smoke"], "禁止"),
   ex("You don't have to bring anything.", "你什么都不用带。", ["don't have to bring"], "不必")
  ]),
  sec("should 建议 + had better 最好", "should = 应该（建议）；had better = 最好（后接原形，否定 had better not）。", [
   ex("You should see a doctor.", "你应该去看医生。", ["should see"], "建议"),
   ex("We had better leave now.", "我们最好现在就走。", ["had better leave"], "最好"),
   ex("You had better not be late.", "你最好不要迟到。", ["had better not be"], "否定")
  ]),
  sec("情态动词表推测：must / can't / may", "现在推测：must 一定、can't 不可能、may/might 可能；对过去推测用 must have done / can't have done。", [
   ex("He must be at home now.", "他现在一定在家。", ["must be"], "肯定推测"),
   ex("She can't be tired; she just woke up.", "她不可能累，她刚睡醒。", ["can't be"], "否定推测"),
   ex("They may have missed the train.", "他们可能错过了火车。", ["may have missed"], "对过去的推测")
  ])
 ],
 "pitfalls": ["情态动词后接动词原形：He can plays 是错的，应为 He can play。", "mustn't（禁止）不等于 don't have to（不必）。", "could 可表过去能力，但“过去某次成功做到”用 was able to。"],
 "mistakes": [
  {"wrong": "You mustn't finish it today; you can do it tomorrow.", "right": "You don't have to finish it today.", "why": "不必做用 don't have to，mustn't 是禁止。"},
  {"wrong": "She can sings well.", "right": "She can sing well.", "why": "情态动词后接动词原形。"}
 ],
 "selfcheck": [
  {"q": "You ____ (不必) worry; everything will be fine.", "a": "don't have to", "why": "不必用 don't have to。"},
  {"q": "He ____ (一定) be tired after the long trip.", "a": "must", "why": "肯定的推测用 must。"}
 ]
})

NEW.append({
 "id": 22, "title": "条件句：零/一/二/三条件句一次讲清", "category": "句式·条件", "level": "进阶",
 "est_minutes": 8, "tags": ["条件句", "if", "虚拟语气", "第一条件句"],
 "content": "1、条件句结构：if 从句（条件）+ 主句（结果）。if 从句可放句首或句尾，放句首要加逗号。\nIf it rains, we will stay at home. 如果下雨，我们就待在家。\n2、零条件句：客观真理或习惯，if + 一般现在，主句一般现在。\nIf you heat ice, it melts. 如果你加热冰，它就会融化。\n3、第一条件句：很可能发生，if + 一般现在，主句 will + 原形（主将从现）。\nIf you study hard, you will pass the exam. 如果你努力学习，你就会通过考试。\n4、第二条件句：与现在事实相反，if + 过去式，主句 would + 原形；be 一律用 were。\nIf I were you, I would try again. 如果我是你，我会再试一次。\n5、第三条件句：与过去事实相反，if + had done，主句 would have done。\nIf I had studied harder, I would have passed. 如果我当时更努力学习，我就通过了。\n6、高级省略：were/had/should 提前省略 if。\nHad I known, I would have told you. 要是我早知道，我就告诉你了。\n【记】零现现、一现will、二过would、三had done would have done。\n【坑】从句永远不用将来时：If it will rain 是错的。\n【自测】If I ____ (be) you, I would take the job. → were。",
 "source": "浙江专升本考纲·虚拟语气与条件句 + LetMeEnglish 条件句专题 + VocaFlash ADHD 重写", "cefr": "B1",
 "formula": "零 if+现在→现在 · 一 if+现在→will · 二 if+过去→would · 三 if+had done→would have done",
 "sections": [
  sec("什么是条件句", "if 从句给出条件，主句给出结果；if 从句放句首时后面加逗号。", [
   ex("If it rains, we will stay at home.", "如果下雨，我们就待在家。", ["If it rains", "will stay"], "条件 + 结果"),
   ex("We will go out if the weather is fine.", "如果天气好我们就出去。", ["will go out"], "if 放句尾不加逗号")
  ]),
  sec("零条件句：客观真理与习惯", "if + 一般现在，主句一般现在。表示永远成立的事实或固定习惯。", [
   ex("If you heat ice, it melts.", "如果你加热冰，它就会融化。", ["heat", "melts"], "客观事实"),
   ex("If I get up late, I am late for school.", "如果我起晚了，上学就会迟到。", ["get up late", "am late"], "固定习惯")
  ]),
  sec("第一条件句：真实将来（主将从现）", "if + 一般现在，主句 will + 原形。从句用一般现在表将来，绝不用 will。", [
   ex("If it rains tomorrow, we will stay home.", "如果明天下雨，我们就待在家。", ["rains", "will stay"], "从句用现在时"),
   ex("If you study hard, you will pass the exam.", "如果你努力学习，你就会通过考试。", ["study", "will pass"], "真实可能")
  ]),
  sec("第二条件句：与现在事实相反", "if + 过去式，主句 would + 原形。be 动词一律用 were（虚拟语气）。", [
   ex("If I were you, I would try again.", "如果我是你，我会再试一次。", ["were", "would try"], "be 用 were"),
   ex("If he had more time, he would travel.", "如果他有更多时间，他会去旅行。", ["had", "would travel"], "现在不成立")
  ]),
  sec("第三条件句：与过去事实相反", "if + had + 过去分词，主句 would have + 过去分词。表达“当时要是…就好了”。", [
   ex("If I had studied harder, I would have passed.", "如果我当时更努力学习，我就通过了。", ["had studied", "would have passed"], "后悔过去"),
   ex("If she had come, we would have been happy.", "如果她当时来了，我们会很高兴。", ["had come", "would have been"], "过去没发生")
  ]),
  sec("省略 if 的倒装（高级版）", "正式语体中，were/had/should 可提前到主语前并省略 if。", [
   ex("Had I known, I would have told you.", "要是我早知道，我就告诉你了。", ["Had I known"], "= If I had known"),
   ex("Were she here, she would help us.", "如果她在这里，她会帮我们。", ["Were she here"], "= If she were here")
  ])
 ],
 "pitfalls": ["第一条件句从句用一般现在：If it will rain 错，If it rains 对。", "虚拟语气 be 一律用 were：If I was you 错，If I were you 对。", "主句用 will/would 时，从句绝不能再出现 will/would。"],
 "mistakes": [
  {"wrong": "If it will rain, we will stay home.", "right": "If it rains, we will stay home.", "why": "条件从句用一般现在表将来。"},
  {"wrong": "If I was you, I would study.", "right": "If I were you, I would study.", "why": "虚拟语气 be 一律用 were。"}
 ],
 "selfcheck": [
  {"q": "If I ____ (be) you, I would take the job.", "a": "were", "why": "虚拟现在 be 用 were。"},
  {"q": "If he had got up earlier, he ____ (not miss) the bus.", "a": "wouldn't have missed", "why": "第三条件句 would have done。"}
 ]
})

NEW.append({
 "id": 23, "title": "间接引语：转述句“三变”法则", "category": "句式·引语", "level": "进阶",
 "est_minutes": 9, "tags": ["间接引语", "转述句", "宾语从句", "reported speech"],
 "content": "1、直接引语转间接引语要做“三变”：人称变、时态退一格、时间地点词变。\nHe said, “I am busy.” → He said that he was busy. 他说他很忙。\n2、时态后退一格：现在→过去，过去→过去完成，will→would，can→could。\n“I like music.” → He said he liked music. 他说他喜欢音乐。\n3、疑问句转述：用 if/whether 或原疑问词连接，语序变陈述语序（主语+谓语）。\n“Are you OK?” → He asked if I was OK. 他问我是否还好。\n4、祈使句转述：命令用 tell sb to do，请求用 ask sb to do，否定加 not。\n“Open the door.” → He told me to open the door. 他让我开门。\n5、时间地点词变化：now→then，today→that day，tomorrow→the next day，yesterday→the day before，here→there。\n“I will come tomorrow.” → He said he would come the next day. 他说他第二天会来。\n6、客观真理、现在的习惯、还没发生的将来时，时态可以不变。\nHe said the earth goes around the sun. 他说地球绕着太阳转。\n【记】人称变、时态退、时间地点跟着换。\n【坑】疑问句转述必须用陈述语序。\n【自测】She asked me if I ____ (like) coffee. → liked。",
 "source": "浙江专升本考纲·宾语从句与引语 + LetMeEnglish 转述句型 + VocaFlash ADHD 重写", "cefr": "B2",
 "formula": "转述三变：人称+时态退格+时间地点 · 疑问句 if/疑问词+陈述语序 · 祈使句 tell/ask sb (not) to do",
 "sections": [
  sec("三变法则：人称、时态、时间地点", "去掉引号变成宾语从句；人称跟着说话人变，时态退一格，时间地点词替换。", [
   ex("He said, “I am busy.” → He said that he was busy.", "他说他很忙。", ["said that he was"], "人称+时态都变"),
   ex("She said, “I will come.” → She said she would come.", "她说她会来。", ["would come"], "will→would")
  ]),
  sec("时态后退一格（backshift）", "一般现在→一般过去，现在进行→过去进行，现在完成→过去完成，will→would，can→could。", [
   ex("“I like music.” → He said he liked music.", "他说他喜欢音乐。", ["liked"], "现在→过去"),
   ex("“I have finished.” → She said she had finished.", "她说她已完成。", ["had finished"], "完成时再退一格"),
   ex("“I can swim.” → He said he could swim.", "他说他会游泳。", ["could swim"], "can→could")
  ]),
  sec("疑问句转述：if / 疑问词 + 陈述语序", "一般疑问句用 if/whether；特殊疑问句保留原疑问词；语序必须是“主语+谓语”。", [
   ex("“Are you OK?” → He asked if I was OK.", "他问我是否还好。", ["asked if I was"], "一般疑问用 if"),
   ex("“Where do you live?” → She asked where I lived.", "她问我住在哪里。", ["where I lived"], "特殊疑问+陈述语序")
  ]),
  sec("祈使句转述：tell/ask sb to do", "命令用 tell sb to do；请求用 ask sb to do；否定在 to 前加 not。", [
   ex("“Open the door.” → He told me to open the door.", "他让我开门。", ["told me to open"], "命令"),
   ex("“Don't be late.” → She told me not to be late.", "她叫我别迟到。", ["not to be"], "否定加 not")
  ]),
  sec("时间地点词变化", "now→then，today→that day，tomorrow→the next day，yesterday→the day before，here→there。", [
   ex("“I will come tomorrow.” → He said he would come the next day.", "他说他第二天会来。", ["the next day"], "tomorrow 后移一天"),
   ex("“I saw her yesterday.” → She said she had seen her the day before.", "她说她前一天见过她。", ["the day before"], "yesterday 前移一天")
  ]),
  sec("时态不变的情况", "转述客观真理、现在的习惯或还没发生的将来动作时，时态可以不变。", [
   ex("He said the earth goes around the sun.", "他说地球绕着太阳转。", ["goes"], "客观真理不变"),
   ex("She said she will call you.", "她说她会给你打电话。", ["will call"], "还没发生可不变")
  ])
 ],
 "pitfalls": ["疑问句转述用陈述语序：He asked where did I live 是错的。", "say 后不接人：He said me 错，He told me 对。", "转述客观真理时态不变。"],
 "mistakes": [
  {"wrong": "She asked me where did I live.", "right": "She asked me where I lived.", "why": "转述疑问句用陈述语序。"},
  {"wrong": "He said me that he was tired.", "right": "He told me that he was tired.", "why": "say 不接人，接人用 tell。"}
 ],
 "selfcheck": [
  {"q": "He said, “I am reading.” → He said he ____ (read).", "a": "was reading", "why": "现在进行→过去进行。"},
  {"q": "She asked me if I ____ (like) coffee.", "a": "liked", "why": "一般现在→一般过去。"}
 ]
})

NEW.append({
 "id": 24, "title": "疑问句全家桶：一般/特殊/选择/反意/间接", "category": "句式·疑问", "level": "入门",
 "est_minutes": 7, "tags": ["疑问句", "一般疑问句", "特殊疑问句", "反意疑问句", "间接问句"],
 "content": "1、一般疑问句：be/助动词/情态动词提前到主语前，回答 yes/no。\nAre you a student? 你是学生吗？\nDoes she like music? 她喜欢音乐吗？\nDid you finish your homework? 你完成作业了吗？\n2、特殊疑问句：疑问词 + 一般疑问句语序；问主语时语序不变。\nWhere do you live? 你住在哪里？\nWho broke the window? 谁打破了窗户？\n3、选择疑问句：用 or 连接两个选项，不能用 yes/no 回答。\nDo you want tea or coffee? 你想喝茶还是咖啡？\n4、反意疑问句：前肯后否、前否后肯；I am 对应 aren't I。\nYou are a student, aren't you? 你是学生，对吗？\n5、间接问句（礼貌询问）：Could you tell me + 陈述语序。\nCould you tell me where the station is? 你能告诉我车站在哪吗？\n6、how 短语：how long 多久，how often 多久一次，how far 多远，how many/much 多少。\nHow long have you lived here? 你在这里住多久了？\n【记】be/助/情提前是一般；疑问词开头是特殊；前肯后否是反意。\n【坑】间接问句必须陈述语序。\n【自测】____ you like apples? → Do。",
 "source": "浙江专升本考纲·疑问句 + LetMeEnglish 问句专题 + VocaFlash ADHD 重写", "cefr": "A2",
 "formula": "一般 be/助/情提前 · 特殊 疑问词+一般疑问 · 选择 or · 反意 前肯后否 · 间接 陈述语序",
 "sections": [
  sec("一般疑问句：提前 be/助动词/情态动词", "有 be 提前 be，有助动词/情态动词提前；都没有就加 do/does/did。回答用 yes/no。", [
   ex("Are you a student?", "你是学生吗？", ["Are you"], "be 提前"),
   ex("Does she like music?", "她喜欢音乐吗？", ["Does she like"], "加 does"),
   ex("Did you finish your homework?", "你完成作业了吗？", ["Did you finish"], "过去加 did")
  ]),
  sec("特殊疑问句：疑问词 + 一般疑问语序", "what/who/where/when/why/how 引导；问主语时语序不变，不加助动词。", [
   ex("Where do you live?", "你住在哪里？", ["Where do you live"], "疑问词开头"),
   ex("Why are you late?", "你为什么迟到？", ["Why are you"], "be 紧随"),
   ex("Who broke the window?", "谁打破了窗户？（问主语）", ["Who broke"], "问主语语序不变")
  ]),
  sec("选择疑问句：or 连接选项", "提供两个或多个选项用 or 连接，不能只答 yes/no。", [
   ex("Do you want tea or coffee?", "你想喝茶还是咖啡？", ["tea or coffee"], "二选一"),
   ex("Is he a teacher or a doctor?", "他是老师还是医生？", ["teacher or a doctor"], "判断身份")
  ]),
  sec("反意疑问句：前肯后否、前否后肯", "附加问句与主句相反；用 be/助动词/情态动词 + 人称代词；I am → aren't I。", [
   ex("You are a student, aren't you?", "你是学生，对吗？", ["aren't you"], "前肯后否"),
   ex("She can't swim, can she?", "她不会游泳，对吗？", ["can she"], "前否后肯"),
   ex("I am right, aren't I?", "我对的，对吗？", ["aren't I"], "I am 配 aren't I")
  ]),
  sec("间接问句：礼貌询问", "Could you tell me / Do you know + 陈述语序。疑问词后接“主语+谓语”。", [
   ex("Could you tell me where the station is?", "你能告诉我车站在哪吗？", ["where the station is"], "陈述语序"),
   ex("Do you know when the meeting starts?", "你知道会议什么时候开始吗？", ["when the meeting starts"], "when + 陈述语序")
  ]),
  sec("how 短语疑问词", "how long 多久（时间长度）、how often 多久一次、how far 多远、how many/much 多少。", [
   ex("How long have you lived here?", "你在这里住多久了？", ["How long"], "时间长度"),
   ex("How often do you exercise?", "你多久锻炼一次？", ["How often"], "频率")
  ])
 ],
 "pitfalls": ["特殊疑问句答语不能只答 yes/no。", "问主语的特殊疑问句不加助动词：Who did break 错，Who broke 对。", "反意疑问句：Let's…用 shall we，祈使句用 will you。"],
 "mistakes": [
  {"wrong": "Who did break the window?", "right": "Who broke the window?", "why": "问主语时不用助动词。"},
  {"wrong": "Could you tell me where is the station?", "right": "Could you tell me where the station is?", "why": "间接问句用陈述语序。"}
 ],
 "selfcheck": [
  {"q": "____ you like apples?（一般疑问句）", "a": "Do", "why": "实义动词的一般疑问句加 do。"},
  {"q": "____ far is it from here to the school?", "a": "How", "why": "询问距离用 how far。"}
 ]
})

NEW.append({
 "id": 25, "title": "词序与副词：语序对了，句子就顺了", "category": "词法·语序", "level": "进阶",
 "est_minutes": 7, "tags": ["词序", "副词位置", "形容词顺序", "频度副词"],
 "content": "1、基本语序：主语+谓语+宾语+地点+时间。\nI met my friend in the park yesterday. 我昨天在公园遇到了我的朋友。\n2、频度副词位置：be 后、实义动词前、助动词与动词之间。\nHe is always late. 他总是迟到。\nI often go to the library. 我经常去图书馆。\n3、多个形容词顺序：观点→大小→形状→颜色→来源→材料。\na beautiful small round old yellow Chinese wooden table 一张漂亮的小圆旧黄色中国木桌\n4、方式副词放动词后，有宾语放宾语后。\nShe speaks English fluently. 她说英语很流利。\n5、程度副词 very/quite/really/too 放被修饰词前。\nIt is very cold today. 今天非常冷。\n6、地点副词 here/there 放句末；时间副词可放句首。\nPut the book there. 把书放在那里。\nTomorrow we will go shopping. 明天我们去购物。\n【记】频度副词：be 后、实义前；形容词：美小圆旧黄、中国木书房。\n【坑】a red big apple 错，a big red apple 对。\n【自测】She ____ (often is / is often) late. → is often。",
 "source": "浙江专升本考纲·词序与副词 + LetMeEnglish 语序/副词专题 + VocaFlash ADHD 重写", "cefr": "B1",
 "formula": "主+谓+宾+地点+时间 · 频度副词 be后实义前 · 形序 观点→大小→形状→颜色→来源→材料",
 "sections": [
  sec("基本语序：谁 做什么 什么 在哪 何时", "英语句子顺序固定：主语+谓语+宾语+地点+时间；时间也可放句首。", [
   ex("I met my friend in the park yesterday.", "我昨天在公园遇到了我的朋友。", ["met my friend in the park yesterday"], "主谓宾+地点+时间"),
   ex("She reads English in the morning.", "她早上读英语。", ["reads English in the morning"], "时间在句末")
  ]),
  sec("频度副词位置：be 后、实义动词前", "always/usually/often/sometimes/never 放在 be 动词后、实义动词前、助动词和动词之间。", [
   ex("He is always late.", "他总是迟到。", ["is always"], "be 后"),
   ex("I often go to the library.", "我经常去图书馆。", ["often go"], "实义动词前"),
   ex("She has never been abroad.", "她从未出过国。", ["has never been"], "助动词与动词之间")
  ]),
  sec("形容词顺序：观点→大小→形状→颜色→来源→材料", "多个形容词修饰同一名词时按固定顺序排列。口诀：美小圆旧黄，中国木书房。", [
   ex("a beautiful small round old yellow Chinese wooden table", "一张漂亮的小圆旧黄色中国木桌", ["beautiful small round old yellow Chinese wooden"], "完整顺序"),
   ex("two big black dogs", "两只大黑狗", ["big black"], "大小在颜色前")
  ]),
  sec("方式副词：动词后或宾语后", "quickly/slowly/carefully 等描述“怎么做”，放动词后；有宾语放宾语后。", [
   ex("She speaks English fluently.", "她说英语很流利。", ["speaks English fluently"], "宾语后"),
   ex("He drove carefully.", "他开车很小心。", ["drove carefully"], "动词后")
  ]),
  sec("程度副词：放被修饰词前", "very/quite/really/too 放在形容词或副词前，加强程度。", [
   ex("It is very cold today.", "今天非常冷。", ["very cold"], "修饰形容词"),
   ex("She runs quite fast.", "她跑得相当快。", ["quite fast"], "修饰副词")
  ]),
  sec("地点副词与时间副词位置", "地点副词 here/there 一般放句末；时间副词也可放句首强调。", [
   ex("Put the book there.", "把书放在那里。", ["there"], "地点副词句末"),
   ex("Tomorrow we will go shopping.", "明天我们去购物。", ["Tomorrow"], "时间副词句首")
  ])
 ],
 "pitfalls": ["频度副词一般不放句首（sometimes/often 可例外）。", "多个形容词顺序常考：a red big apple 错，a big red apple 对。", "形容词修饰名词放前面，方式副词修饰动词放后面。"],
 "mistakes": [
  {"wrong": "He always is happy.", "right": "He is always happy.", "why": "频度副词放在 be 动词后。"},
  {"wrong": "a red big apple", "right": "a big red apple", "why": "大小在颜色前。"}
 ],
 "selfcheck": [
  {"q": "She ____ (often is / is often) late for class.", "a": "is often", "why": "频度副词在 be 后。"},
  {"q": "正确语序：a ____ (wooden old) chair。", "a": "old wooden", "why": "新旧在材料前。"}
 ]
})

NEW.append({
 "id": 26, "title": "限定词易混点：both/either/neither 与 a few/a little", "category": "词法·限定词", "level": "进阶",
 "est_minutes": 8, "tags": ["限定词", "both", "either", "neither", "a few", "a little", "another", "so", "such"],
 "content": "1、两者范围：both 两者都（复数），either 两者任一（单数），neither 两者都不（单数）。\nBoth answers are correct. 两个答案都对。\nNeither answer is right. 两个答案都不对。\n2、another 另一个；other 其他的（+名词）；others 其他人/物；the other 两者中另一个。\nI don't like this one; show me another. 我不喜欢这个，给我看另一个。\nHe has two sons. One is a doctor, the other is a teacher. 他有两个儿子，一个是医生，另一个是老师。\n3、much+不可数，many+可数复数；a little+不可数（有一点），a few+可数（有几个）；a lot of 两者都可。\nThere isn't much water in the bottle. 瓶子里水不多了。\nI have a few friends in Beijing. 我在北京有几个朋友。\n4、some 用于肯定和请求，any 用于否定和疑问，也可表示“任何”。\nI have some questions. 我有一些问题。\nDo you have any questions? 你有什么问题吗？\n5、every 强调整体，each 强调个体；every 不能指两者，each 可以。\nEvery student has a book. 每个学生都有一本书。\n6、so + 形容词/副词；such + 名词（such a/an + adj + n）。\nIt is so hot today. 今天真热。\nShe is such a kind girl. 她是个这么好的女孩。\n【记】两者：都 both、任一 either、都不 neither；数量：few 可数、little 不可数。\n【坑】neither 作主语谓语用单数。\n【自测】There is ____ (a few/a little) milk in the cup. → a little。",
 "source": "浙江专升本考纲·限定词 + LetMeEnglish 限定词专题 + VocaFlash ADHD 重写", "cefr": "B2",
 "formula": "both 都/either 任一/neither 都不 · a few 几个(可数)/a little 一点(不可数) · so+adj / such+n",
 "sections": [
  sec("both / either / neither：两者范围", "both 两者都（谓语复数）；either 两者任一（谓语单数）；neither 两者都不（谓语单数）。", [
   ex("Both answers are correct.", "两个答案都对。", ["Both answers are"], "都"),
   ex("You can take either road.", "两条路你走哪条都行。", ["either road"], "任一"),
   ex("Neither answer is right.", "两个答案都不对。", ["Neither answer is"], "都不")
  ]),
  sec("another / other / others / the other", "another 另一个（再一个）；other 其他的（+名词）；others 其他人/物；the other 两者中另一个。", [
   ex("I don't like this one; show me another.", "我不喜欢这个，给我看另一个。", ["another"], "再一个"),
   ex("Some students like tea; others like coffee.", "一些学生喜欢茶，另一些喜欢咖啡。", ["others"], "另一些人"),
   ex("He has two sons. One is a doctor, the other is a teacher.", "他有两个儿子，一个是医生，另一个是老师。", ["the other"], "两者中另一个")
  ]),
  sec("much/many / a little/a few / a lot of", "much+不可数，many+可数复数；a little 有一点（不可数），a few 有几个（可数）；a lot of 两者都可。", [
   ex("There isn't much water in the bottle.", "瓶子里水不多了。", ["much water"], "water 不可数"),
   ex("I have a few friends in Beijing.", "我在北京有几个朋友。", ["a few friends"], "friends 可数"),
   ex("Add a little salt, please.", "请加一点盐。", ["a little salt"], "salt 不可数")
  ]),
  sec("some / any：肯定与否定", "some 用于肯定和请求/邀请；any 用于否定和疑问，也可表示“任何”。", [
   ex("I have some questions.", "我有一些问题。", ["some questions"], "肯定"),
   ex("Do you have any questions?", "你有什么问题吗？", ["any questions"], "疑问"),
   ex("You can ask any teacher.", "你可以问任何老师。", ["any teacher"], "任何")
  ]),
  sec("every / each：每一个", "every 强调整体，each 强调个体；each 可接 of 短语，every 不能；every 不指两者。", [
   ex("Every student has a book.", "每个学生都有一本书。", ["Every student has"], "强调整体"),
   ex("Each of them has a ticket.", "他们每个人都有票。", ["Each of them has"], "强调个体")
  ]),
  sec("so / such：如此", "so + 形容词/副词；such + 名词，such a/an + 形容词 + 名词。", [
   ex("It is so hot today.", "今天真热。", ["so hot"], "so+形容词"),
   ex("She is such a kind girl.", "她是个这么好的女孩。", ["such a kind"], "such a + 形 + 名")
  ])
 ],
 "pitfalls": ["neither/either 作主语谓语用单数：Neither of them are 错，is 对。", "a few（有几个）≠ few（几乎没有）；a little（有一点）≠ little（几乎没有）。", "so 接形容词，such 接名词：so a good book 错，such a good book 对。"],
 "mistakes": [
  {"wrong": "Neither of the answers are correct.", "right": "Neither of the answers is correct.", "why": "neither 作主语谓语用单数。"},
  {"wrong": "It is so a good chance.", "right": "It is such a good chance.", "why": "such + 名词。"}
 ],
 "selfcheck": [
  {"q": "There is ____ (a few / a little) milk in the cup.", "a": "a little", "why": "milk 不可数。"},
  {"q": "I have two pens. One is red, ____ (the other / another) is blue.", "a": "the other", "why": "两者中的另一个用 the other。"}
 ]
})

NEW.append({
 "id": 27, "title": "There/It 句型与简短回应：So am I / Neither do I", "category": "句式·句型", "level": "进阶",
 "est_minutes": 7, "tags": ["There be", "形式主语", "So do I", "Neither", "简短回应"],
 "content": "1、There be 句型表示“某地有某物”，be 就近原则。\nThere is a book on the desk. 桌子上有一本书。\nThere are many students in the hall. 大厅里有许多学生。\n2、There be 表存在，have 表拥有，不可混用。\nThere is a garden behind the house. 房子后面有一个花园。\nI have a garden. 我有一个花园。\n3、It 作形式主语：It is + adj + to do，真正主语是后面的 to do。\nIt is important to learn English. 学英语很重要。\n4、It 表时间/天气/距离。\nIt is raining outside. 外面在下雨。\nIt takes me an hour to get there. 到那里要花我一小时。\n5、简短回应：肯定“我也…”用 So + 助动词 + 主语（倒装）；否定“我也不…”用 Neither/Nor + 助动词 + 主语。\nI like music. So does she. 我喜欢音乐，她也喜欢。\nI don't smoke. Neither does he. 我不抽烟，他也不抽。\n6、辨析：存在用 there，天气/时间/距离/形式主语用 it。\nThere is a cat under the chair. 椅子下面有一只猫。\nIt is cold today. 今天很冷。\n【记】有物 there be，有主 it is；我也是 So 倒装。\n【坑】So I do（确实如此）≠ So do I（我也一样）。\n【自测】There ____ (be) a teacher and two students in the room. → is。",
 "source": "浙江专升本考纲·There be 与 It 句型 + LetMeEnglish there/it 专题 + VocaFlash ADHD 重写", "cefr": "B1",
 "formula": "There be + 名词 + 地点（就近原则）· It is + adj + to do · So/Neither + 助动词 + 主语",
 "sections": [
  sec("There be 句型：某地有某物", "There be + 名词 + 地点。be 由最近的名词决定单复数（就近原则）。", [
   ex("There is a book on the desk.", "桌子上有一本书。", ["There is a book"], "单数"),
   ex("There are many students in the hall.", "大厅里有许多学生。", ["There are many students"], "复数"),
   ex("There is a pen and two books on the table.", "桌子上有一支笔和两本书。", ["There is a pen"], "就近原则")
  ]),
  sec("There be 与 have 的区别", "There be 表示“存在”，have 表示“拥有”。", [
   ex("There is a garden behind the house.", "房子后面有一个花园。", ["There is a garden"], "存在"),
   ex("I have a garden.", "我有一个花园。", ["have a garden"], "拥有")
  ]),
  sec("It 作形式主语：It is + adj + to do", "真正的主语是后面的 to do 时，用 It 开头占位。", [
   ex("It is important to learn English.", "学英语很重要。", ["It is important to learn"], "形式主语"),
   ex("It is easy to make mistakes.", "犯错很容易。", ["It is easy to make"], "真正主语是 to make")
  ]),
  sec("It 表时间、天气、距离", "描述天气、时间、距离以及花费都用 It 开头。", [
   ex("It is raining outside.", "外面在下雨。", ["It is raining"], "天气"),
   ex("It takes me an hour to get there.", "到那里要花我一小时。", ["It takes me an hour"], "花费")
  ]),
  sec("简短回应：So + 助动词 + 主语", "肯定“我也…”：So + 助动词/be/情态动词 + 主语（倒装）。否定“我也不…”：Neither/Nor + 助动词 + 主语。", [
   ex("I like music. So does she.", "我喜欢音乐，她也喜欢。", ["So does she"], "我也（肯定）"),
   ex("He can swim. So can I.", "他会游泳，我也会。", ["So can I"], "情态动词"),
   ex("I don't smoke. Neither does he.", "我不抽烟，他也不抽。", ["Neither does he"], "我也不（否定）")
  ]),
  sec("there / it 易混辨析", "表示“存在某物”用 there；表示天气/时间/距离/形式主语用 it。", [
   ex("There is a cat under the chair.", "椅子下面有一只猫。", ["There is a cat"], "存在"),
   ex("It is cold today.", "今天很冷。", ["It is cold"], "天气")
  ])
 ],
 "pitfalls": ["There be 就近原则：There is a pen and two books（is 跟着最近的 a pen）。", "So I do（同意“确实如此”）≠ So do I（我也一样），语序不同意思不同。", "There have 是错误表达。"],
 "mistakes": [
  {"wrong": "There have a lot of trees.", "right": "There are a lot of trees.", "why": "表示存在用 there be，不用 have。"},
  {"wrong": "— I am a student. — So I am.", "right": "— I am a student. — So am I.", "why": "表示“我也是”要倒装。"}
 ],
 "selfcheck": [
  {"q": "There ____ (be) a teacher and two students in the room.", "a": "is", "why": "就近原则，最近的是 a teacher。"},
  {"q": "— I have finished. — So ____ I.", "a": "have", "why": "“我也是”用 So have I 倒装。"}
 ]
})

NEW.append({
 "id": 28, "title": "祈使句、感叹句与使役结构", "category": "句式·特殊", "level": "入门",
 "est_minutes": 7, "tags": ["祈使句", "感叹句", "使役结构", "have sth done", "make sb do"],
 "content": "1、祈使句：动词原形开头表命令/请求/建议；否定加 Don't；礼貌加 please。\nOpen the window, please. 请打开窗户。\nDon't be late again. 别再迟到了。\n2、感叹句：What + 名词 / How + 形容词。\nWhat a beautiful girl she is! 她是个多漂亮的女孩啊！\nHow fast he runs! 他跑得多快啊！\n3、使役结构：have/get sth done 表示让别人做或遭遇某事。\nI had my hair cut yesterday. 我昨天理发了。\n4、make/let 使役：make sb do / let sb do 后接不带 to 的原形；被动语态才加 to。\nThe joke made us laugh. 这个笑话让我们大笑。\nHe was made to work overtime. 他被迫加班。\n5、had better do 最好做；would rather do 宁愿做；否定加 not。\nYou had better take an umbrella. 你最好带把伞。\n6、感叹句主谓不倒装，结尾用感叹号。\nHow interesting the story is! 这个故事多有趣啊！\nWhat an interesting story it is! 多有趣的故事啊！\n【记】祈使原形开头；感叹 What 名 How 形；使役 make sb do。\n【坑】感叹句不可数名词不加 a/an：What good news。\n【自测】____ (What/How) beautiful the flowers are! → How。",
 "source": "浙江专升本考纲·特殊句式 + LetMeEnglish 祈使/感叹专题 + VocaFlash ADHD 重写", "cefr": "B1",
 "formula": "祈使 原形开头 · 感叹 What+n / How+adj · 使役 have/get sth done · make/let sb do",
 "sections": [
  sec("祈使句：动词原形开头", "命令/请求/建议用动词原形开头；否定在句首加 Don't；请求加 please。", [
   ex("Open the window, please.", "请打开窗户。", ["Open the window"], "请求"),
   ex("Don't be late again.", "别再迟到了。", ["Don't be late"], "否定"),
   ex("Let's go together.", "我们一起去吧。", ["Let's go"], "建议")
  ]),
  sec("感叹句：What + 名词 / How + 形容词", "What (+a/an) + 形容词 + 名词 + 主语+谓语！How + 形容词/副词 + 主语+谓语！", [
   ex("What a beautiful girl she is!", "她是个多漂亮的女孩啊！", ["What a beautiful girl"], "What + 名词"),
   ex("What nice weather it is!", "天气多好啊！", ["What nice weather"], "不可数不加 a"),
   ex("How fast he runs!", "他跑得多快啊！", ["How fast"], "How + 副词")
  ]),
  sec("使役结构：have/get sth done", "让别人做某事或遭遇某事：have/get + 宾语 + 过去分词。", [
   ex("I had my hair cut yesterday.", "我昨天理发了。", ["had my hair cut"], "让别人剪"),
   ex("She had her car repaired.", "她让人修了车。", ["had her car repaired"], "找人修")
  ]),
  sec("make/let 使役：后接原形", "make（迫使）、let（允许）后接不带 to 的原形；被动语态要加 to（be made to do）。", [
   ex("The joke made us laugh.", "这个笑话让我们大笑。", ["made us laugh"], "make sb do"),
   ex("Let me help you.", "让我帮你吧。", ["Let me help"], "let sb do"),
   ex("He was made to work overtime.", "他被迫加班。", ["was made to work"], "被动加 to")
  ]),
  sec("had better 与 would rather", "had better do（最好做）、would rather do（宁愿做）；否定都在后加 not。", [
   ex("You had better take an umbrella.", "你最好带把伞。", ["had better take"], "最好"),
   ex("I would rather stay at home.", "我宁愿待在家。", ["would rather stay"], "宁愿")
  ]),
  sec("感叹句主谓不倒装", "感叹句结尾用感叹号，主谓语序与陈述句相同。", [
   ex("How interesting the story is!", "这个故事多有趣啊！", ["How interesting"], "How + 形"),
   ex("What an interesting story it is!", "多有趣的故事啊！", ["What an interesting story"], "What a/an + 形 + 名")
  ])
 ],
 "pitfalls": ["感叹句：What a/an + 形容词 + 单数名词；不可数/复数不加 a/an：What good news。", "make/let 后接动词原形，被动才加 to。", "had better 后接原形，不是 to do。"],
 "mistakes": [
  {"wrong": "What a good news it is!", "right": "What good news it is!", "why": "news 不可数，不加 a。"},
  {"wrong": "He was made work late.", "right": "He was made to work late.", "why": "使役动词被动语态要加 to。"}
 ],
 "selfcheck": [
  {"q": "____ (What/How) beautiful the flowers are!", "a": "How", "why": "后面直接接形容词 beautiful，用 How。"},
  {"q": "I had my bike ____ (repair) yesterday.", "a": "repaired", "why": "have sth done，用过去分词。"}
 ]
})

# 去重并合并
seen = set()
out = []
for t in tuts + NEW:
    if t["id"] in seen:
        continue
    seen.add(t["id"])
    out.append(t)
out.sort(key=lambda t: t["id"])
data["tutorials"] = out
P.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
print("tutorials total:", len(out))
print("added ids:", [t["id"] for t in NEW])

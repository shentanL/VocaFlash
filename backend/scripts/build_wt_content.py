# -*- coding: utf-8 -*-
"""生成「写作模板库 + 翻译技巧课」数据（浙江专升本英语 Part III 翻译 + Part IV 写作）。
借鉴知乎/小红书高分模板思路 + ADHD 化：口诀、中英对照句子框架、可套用练习。
用法: python scripts/build_wt_content.py
"""
import json
from pathlib import Path

OUT_T = Path.cwd() / "backend" / "app" / "data" / "writing_templates.json"
OUT_S = Path.cwd() / "backend" / "app" / "data" / "translation_skills.json"


def frame(en, cn):
    return {"en": en, "cn": cn}


def phrase(en, cn):
    return {"en": en, "cn": cn}


def P(stem, answer, cn):
    return {"stem": stem, "answer": answer, "cn": cn}


TEMPLATES = []


# ---------- T1 议论文·现象说明 ----------
TEMPLATES.append({
    "id": 1, "category": "议论文", "name": "现象说明型（现象 → 原因 → 看法）",
    "scenario": "题目给出现象，让说明现象并谈看法。如「网上购物为什么流行」。",
    "mnemonic": "现象开头引话题，原因写两三条，最后亮观点收尾。",
    "est_minutes": 6,
    "structure": [
        {"title": "第一段 · 引入现象", "frames": [
            frame("With the rapid development of ____, ____ has become increasingly popular among ____.",
                  "随着____的快速发展，____在____中变得越来越流行。"),
            frame("Nowadays, more and more people are ____.", "如今，越来越多的人正在____。"),
        ]},
        {"title": "第二段 · 分析原因", "frames": [
            frame("There are several reasons for this phenomenon. First, ____. Second, ____. Most importantly, ____.",
                  "这个现象有几个原因。第一，____。第二，____。最重要的是，____。"),
            frame("On the one hand, ____. On the other hand, ____.", "一方面，____。另一方面，____。"),
        ]},
        {"title": "第三段 · 我的看法", "frames": [
            frame("As far as I am concerned, ____ is a double-edged sword.", "在我看来，____是一把双刃剑。"),
            frame("Only in this way can we ____.", "只有这样我们才能____。"),
        ]},
    ],
    "phrases": [
        phrase("play an important role in", "在……中起重要作用"),
        phrase("benefit a lot from", "从……中获益很多"),
        phrase("due to / owing to", "由于"),
        phrase("as a result", "结果，因此"),
        phrase("in my opinion", "在我看来"),
    ],
    "sample": {
        "title": "Why Is Online Shopping So Popular?",
        "essay": "With the rapid development of the Internet, online shopping has become increasingly popular among young people. More and more people prefer to buy things on Taobao or Amazon.\nThere are several reasons for this phenomenon. First, online shopping is convenient: people can buy almost anything without leaving home. Second, goods online are often cheaper than those in stores. Most importantly, the express delivery service makes shopping faster than ever.\nAs far as I am concerned, online shopping is a double-edged sword. We should enjoy its convenience but stay careful about product quality and personal information.",
    },
    "practice": [
        P("With the rapid development of ____, online shopping has become increasingly popular.",
          "the Internet", "随着互联网的快速发展，网上购物变得越来越流行。"),
        P("There are several reasons for this phenomenon. First, ____. Second, ____. Most importantly, ____.",
          "it is convenient; goods are cheaper", "这个现象有几个原因。第一，方便；第二，便宜；最重要的是，送货快。"),
        P("As far as I am concerned, online shopping is a ____.", "double-edged sword", "在我看来，网上购物是一把双刃剑。"),
    ],
})

# ---------- T2 议论文·利弊分析 ----------
TEMPLATES.append({
    "id": 2, "category": "议论文", "name": "利弊分析型（优点 → 缺点 → 我的选择）",
    "scenario": "题目问某事物/做法有什么好处和坏处，如「手机对大学生的影响」。",
    "mnemonic": "好处三条顶住，坏处两条翻转，最后一句表态选边。",
    "est_minutes": 6,
    "structure": [
        {"title": "第一段 · 引入", "frames": [
            frame("Nowadays, ____ has become a hot topic among college students.", "如今，____已成为大学生中的热门话题。"),
            frame("Like everything else, ____ has both advantages and disadvantages.",
                  "和其他事物一样，____既有优点也有缺点。"),
        ]},
        {"title": "第二段 · 优点 + 缺点", "frames": [
            frame("On the one hand, ____ brings us great benefits. For example, ____. Besides, ____.",
                  "一方面，____给我们带来很大好处。例如，____。此外，____。"),
            frame("On the other hand, it also causes some problems. For instance, ____. What is worse, ____.",
                  "另一方面，它也带来一些问题。例如，____。更糟糕的是，____。"),
        ]},
        {"title": "第三段 · 我的选择", "frames": [
            frame("As far as I am concerned, the advantages outweigh the disadvantages, so ____.",
                  "在我看来，利大于弊，所以____。"),
            frame("We should make good use of ____ and avoid its bad effects.", "我们应该好好利用____，避免它的不良影响。"),
        ]},
    ],
    "phrases": [
        phrase("on the one hand... on the other hand", "一方面……另一方面……"),
        phrase("for example / for instance", "例如"),
        phrase("what is worse", "更糟糕的是"),
        phrase("outweigh", "超过，胜过"),
        phrase("make good use of", "充分利用"),
    ],
    "sample": {
        "title": "The Influence of the Smartphone on College Students",
        "essay": "Nowadays, the smartphone has become a hot topic among college students. Like everything else, it has both advantages and disadvantages.\nOn the one hand, the smartphone brings us great benefits. For example, we can search for learning materials and communicate with friends at any time. Besides, it offers us endless entertainment.\nOn the other hand, it also causes some problems. For instance, many students are addicted to games and waste too much time. What is worse, staring at the screen all day hurts our eyes.\nAs far as I am concerned, the advantages outweigh the disadvantages. We should make good use of the smartphone and avoid its bad effects.",
    },
    "practice": [
        P("Like everything else, ____ has both advantages and disadvantages.",
          "the smartphone", "和其他事物一样，手机既有优点也有缺点。"),
        P("On the one hand, it brings us great benefits. On the other hand, ____.",
          "it also causes some problems", "一方面它带来很大好处；另一方面它也带来一些问题。"),
        P("As far as I am concerned, the advantages ____ the disadvantages.",
          "outweigh", "在我看来，利大于弊。"),
    ],
})

# ---------- T3 议论文·观点对比 ----------
TEMPLATES.append({
    "id": 3, "category": "议论文", "name": "观点对比型（一些人…另一些人… → 我的观点）",
    "scenario": "题目给出两种对立观点，让你比较并表态，如「大学生是否应该做兼职」。",
    "mnemonic": "有人这样想，有人那样想，最后我站中间讲道理。",
    "est_minutes": 6,
    "structure": [
        {"title": "第一段 · 引出两种观点", "frames": [
            frame("When it comes to ____, people hold different opinions.",
                  "说到____，人们持不同看法。"),
            frame("Some people think that ____, while others argue that ____.",
                  "一些人认为____，而另一些人主张____。"),
        ]},
        {"title": "第二段 · 分别说明理由", "frames": [
            frame("Those who support it believe that ____. For one thing, ____. For another, ____.",
                  "支持它的人认为____。一方面，____。另一方面，____。"),
            frame("However, others hold the opposite view. They point out that ____.",
                  "然而，另一些人持相反观点。他们指出____。"),
        ]},
        {"title": "第三段 · 我的观点", "frames": [
            frame("Personally, I am in favor of ____, because ____.", "就个人而言，我赞成____，因为____。"),
            frame("In a word, ____ is more reasonable and practical.", "总之，____更合理、更实际。"),
        ]},
    ],
    "phrases": [
        phrase("when it comes to", "说到，谈到"),
        phrase("hold different opinions", "持不同看法"),
        phrase("in favor of", "赞成"),
        phrase("for one thing... for another", "一方面……另一方面……"),
        phrase("in a word", "总之"),
    ],
    "sample": {
        "title": "Should College Students Take Part-Time Jobs?",
        "essay": "When it comes to taking part-time jobs, college students hold different opinions. Some think that part-time jobs help them gain working experience, while others argue that they take up too much study time.\nThose who support it believe that students can earn money and learn social skills. For one thing, they become more independent. For another, working experience benefits their future jobs. However, others hold the opposite view. They point out that some students even skip classes for part-time jobs.\nPersonally, I am in favor of taking part-time jobs, because a proper one makes our life richer. In a word, part-time jobs are more reasonable when they do not affect our study.",
    },
    "practice": [
        P("When it comes to ____, people hold different opinions.", "taking part-time jobs", "说到兼职，人们持不同看法。"),
        P("Some people think that ____, while others argue that ____.",
          "it helps gain experience; it wastes study time", "一些人认为能积累经验，另一些人认为浪费时间。"),
        P("Personally, I am ____ favor of taking part-time jobs.", "in", "就个人而言，我赞成做兼职。"),
    ],
})


# ---------- T4 议论文·问题解决 ----------
TEMPLATES.append({
    "id": 4, "category": "议论文", "name": "问题解决型（问题 → 原因 → 办法）",
    "scenario": "题目给出一个社会/校园问题，让你分析原因并提出解决办法，如「大学生沉迷手机」。",
    "mnemonic": "先摆问题，再挖原因，最后给出两三条对策。",
    "est_minutes": 6,
    "structure": [
        {"title": "第一段 · 提出问题", "frames": [
            frame("Nowadays, ____ has become a serious problem that we cannot ignore.",
                  "如今，____已成为我们不能忽视的严重问题。"),
            frame("More and more people are suffering from ____.", "越来越多的人正受到____的困扰。"),
        ]},
        {"title": "第二段 · 分析原因", "frames": [
            frame("There are several reasons behind this problem. To begin with, ____. In addition, ____.",
                  "这个问题背后有几个原因。首先，____。此外，____。"),
        ]},
        {"title": "第三段 · 解决办法", "frames": [
            frame("To solve the problem, effective measures should be taken. For one thing, ____. For another, ____.",
                  "为了解决这个问题，应该采取有效措施。一方面，____。另一方面，____。"),
            frame("Only when everyone makes efforts can the problem be solved.",
                  "只有当每个人都努力时，问题才能被解决。"),
        ]},
    ],
    "phrases": [
        phrase("cannot be ignored", "不能忽视"),
        phrase("to begin with / in addition", "首先 / 此外"),
        phrase("take effective measures", "采取有效措施"),
        phrase("as far as ... is concerned", "就……而言"),
        phrase("only when... can...", "只有当……才……"),
    ],
    "sample": {
        "title": "How to Solve the Problem of Mobile Phone Addiction",
        "essay": "Nowadays, mobile phone addiction has become a serious problem that we cannot ignore. More and more college students spend hours on their phones every day.\nThere are several reasons behind this problem. To begin with, phones provide endless entertainment such as games and short videos. In addition, some students use phones to escape from pressure in real life.\nTo solve the problem, effective measures should be taken. For one thing, schools can organize more outdoor activities to attract students. For another, students themselves should learn to control their screen time. Only when everyone makes efforts can the problem be solved.",
    },
    "practice": [
        P("Nowadays, ____ has become a serious problem that we cannot ignore.",
          "mobile phone addiction", "如今，手机成瘾已成为我们不能忽视的严重问题。"),
        P("To solve the problem, effective ____ should be taken.", "measures", "为了解决这个问题，应该采取有效措施。"),
        P("Only when everyone makes efforts ____ the problem be solved.", "can", "只有当每个人都努力时，问题才能被解决。"),
    ],
})

# ---------- T5 书信·建议信 ----------
TEMPLATES.append({
    "id": 5, "category": "书信", "name": "建议信（帮朋友出主意）",
    "scenario": "朋友/同学来信求助，你回信给建议，如「如何学好英语」。",
    "mnemonic": "开头表同情，中间给三条建议，结尾祝好。",
    "est_minutes": 6,
    "structure": [
        {"title": "开头 · 表明回信目的", "frames": [
            frame("Dear ____,", "亲爱的____："),
            frame("I am sorry to hear that ____. I am writing to offer you some advice.",
                  "听说____我很难过。我写信是想给你一些建议。"),
        ]},
        {"title": "中间 · 给出建议", "frames": [
            frame("First of all, I suggest that you should ____. Besides, it is a good idea to ____. Last but not least, ____.",
                  "首先，我建议你应该____。此外，____是个好主意。最后但同样重要的是，____。"),
        ]},
        {"title": "结尾 · 祝福", "frames": [
            frame("I hope my advice will be of some help to you. If you have any questions, please do not hesitate to write to me.",
                  "希望我的建议对你有帮助。如果你有任何问题，请随时给我写信。"),
            frame("Best wishes!", "祝好！"),
        ]},
    ],
    "phrases": [
        phrase("I am writing to", "我写信是为了"),
        phrase("it is a good idea to", "……是个好主意"),
        phrase("last but not least", "最后但同样重要的是"),
        phrase("do not hesitate to", "不要犹豫，尽管"),
        phrase("be of some help", "有帮助"),
    ],
    "sample": {
        "title": "A Letter of Advice on Learning English",
        "essay": "Dear Li Hua,\nI am sorry to hear that you have trouble learning English. I am writing to offer you some advice.\nFirst of all, I suggest that you should read English aloud every morning. Besides, it is a good idea to watch English movies with subtitles, which helps you improve your listening. Last but not least, try to write an English diary every day.\nI hope my advice will be of some help to you. If you have any questions, please do not hesitate to write to me.\nBest wishes!\nYours,\nWang Ming",
    },
    "practice": [
        P("I am writing to ____ you some advice.", "offer", "我写信是想给你一些建议。"),
        P("I suggest that you ____ read English aloud every morning.", "should", "我建议你应该每天早晨大声读英语。"),
        P("I hope my advice will be of some ____ to you.", "help", "希望我的建议对你有帮助。"),
    ],
})

# ---------- T6 书信·申请信 ----------
TEMPLATES.append({
    "id": 6, "category": "书信", "name": "申请信（申请职位/机会）",
    "scenario": "申请实习、职位、交换生、奖学金等，如「申请暑期实习」。",
    "mnemonic": "表明申请什么，亮出自己优势，期待回复。",
    "est_minutes": 6,
    "structure": [
        {"title": "开头 · 表明申请", "frames": [
            frame("I am writing to apply for the position of ____ advertised in ____.",
                  "我写信是为了申请在____上刊登的____职位。"),
        ]},
        {"title": "中间 · 展示优势", "frames": [
            frame("I am a ____ student majoring in ____. I have ____ years of experience in ____.",
                  "我是____专业的学生。我有____年____方面的经验。"),
            frame("Besides, I am good at ____ and I am always willing to learn.",
                  "此外，我擅长____，并且我总是乐于学习。"),
        ]},
        {"title": "结尾 · 期待回复", "frames": [
            frame("I would appreciate it if you could give me this opportunity. I am looking forward to your reply.",
                  "如果您能给我这个机会，我将不胜感激。期待您的回复。"),
        ]},
    ],
    "phrases": [
        phrase("apply for", "申请"),
        phrase("major in", "主修"),
        phrase("be good at", "擅长"),
        phrase("be willing to", "愿意"),
        phrase("look forward to", "期待"),
    ],
    "sample": {
        "title": "A Letter of Application",
        "essay": "Dear Sir or Madam,\nI am writing to apply for the position of summer intern advertised on the school website.\nI am a junior student majoring in English. I have two years of experience in helping foreign teachers, so I can communicate with foreigners fluently. Besides, I am good at office software and I am always willing to learn.\nI would appreciate it if you could give me this opportunity. I am looking forward to your reply.\nYours sincerely,\nWang Ming",
    },
    "practice": [
        P("I am writing to ____ for the position of summer intern.", "apply", "我写信是为了申请暑期实习生职位。"),
        P("I am a junior student ____ in English.", "majoring", "我是一名主修英语的大三学生。"),
        P("I would appreciate it if you could ____ me this opportunity.", "give", "如果您能给我这个机会，我将不胜感激。"),
    ],
})

# ---------- T7 书信·邀请信 ----------
TEMPLATES.append({
    "id": 7, "category": "书信", "name": "邀请信（请人来参加活动）",
    "scenario": "邀请朋友/外教参加晚会、讲座、比赛等。",
    "mnemonic": "发出邀请，说明时间地点，期待到场。",
    "est_minutes": 5,
    "structure": [
        {"title": "开头 · 发出邀请", "frames": [
            frame("I am writing to invite you to ____, which will be held at ____ on ____.",
                  "我写信是想邀请你参加____，活动将于____在____举行。"),
        ]},
        {"title": "中间 · 活动安排", "frames": [
            frame("The activity will start at ____ and last about ____ hours. There will be ____, and I am sure you will enjoy it.",
                  "活动将于____开始，持续大约____小时。将会有____，我相信你会喜欢的。"),
        ]},
        {"title": "结尾 · 期待到来", "frames": [
            frame("I would be delighted if you could come. Please let me know whether you can make it.",
                  "如果你能来我会很高兴。请告诉我你是否能来。"),
            frame("I am looking forward to your arrival.", "期待你的到来。"),
        ]},
    ],
    "phrases": [
        phrase("invite you to", "邀请你参加"),
        phrase("be held at", "在……举行"),
        phrase("last about ... hours", "持续大约……小时"),
        phrase("be delighted to", "很高兴"),
        phrase("make it", "能来，能到场"),
    ],
    "sample": {
        "title": "A Letter of Invitation",
        "essay": "Dear Professor Smith,\nI am writing to invite you to the English Speech Contest, which will be held in the school hall on Friday afternoon.\nThe contest will start at 2:30 p.m. and last about two hours. There will be twenty contestants, and I am sure you will enjoy their wonderful performances. After the contest, we would like to hear your comments.\nI would be delighted if you could come. Please let me know whether you can make it.\nI am looking forward to your arrival.\nYours sincerely,\nWang Ming",
    },
    "practice": [
        P("I am writing to ____ you to the English Speech Contest.", "invite", "我写信是想邀请你参加英语演讲比赛。"),
        P("The contest will be ____ in the school hall.", "held", "比赛将在学校礼堂举行。"),
        P("I would be ____ if you could come.", "delighted", "如果你能来我会很高兴。"),
    ],
})


# ---------- T8 通知 Notice ----------
TEMPLATES.append({
    "id": 8, "category": "通知", "name": "通知 Notice（写给大家看）",
    "scenario": "学生会/学校发布活动通知，如「英语角活动通知」。",
    "mnemonic": "标题 Notice，时间地点要写清，参加方式最后说。",
    "est_minutes": 5,
    "structure": [
        {"title": "标题 + 开头", "frames": [
            frame("Notice", "通知"),
            frame("In order to ____, our school will hold ____ on ____.", "为了____，我校将于____举办____。"),
        ]},
        {"title": "中间 · 具体安排", "frames": [
            frame("The activity will be held at ____ from ____ to ____. Anyone who is interested is warmly welcome.",
                  "活动将于____在____举行，从____到____。欢迎任何感兴趣的人参加。"),
        ]},
        {"title": "结尾 · 落款", "frames": [
            frame("Please contact ____ for more information.", "如需了解更多信息，请联系____。"),
            frame("The Students' Union", "学生会"),
        ]},
    ],
    "phrases": [
        phrase("in order to", "为了"),
        phrase("be warmly welcome", "受到热烈欢迎"),
        phrase("for more information", "了解更多信息"),
        phrase("contact", "联系"),
    ],
    "sample": {
        "title": "Notice",
        "essay": "Notice\nIn order to help students improve their spoken English, the English Corner will be held on Friday evening.\nThe activity will be held in the school garden from 7:00 p.m. to 9:00 p.m. Anyone who is interested is warmly welcome. A foreign teacher will join us to talk about interesting topics.\nPlease contact the Students' Union for more information.\nThe Students' Union",
    },
    "practice": [
        P("In order to help students improve their spoken English, the English Corner will be ____ on Friday evening.",
          "held", "为了帮助学生提高英语口语，英语角将于周五晚上举行。"),
        P("Anyone who is interested is warmly ____.", "welcome", "欢迎任何感兴趣的人参加。"),
        P("Please ____ the Students' Union for more information.", "contact", "如需了解更多信息，请联系学生会。"),
    ],
})

# ---------- T9 图表作文 ----------
TEMPLATES.append({
    "id": 9, "category": "图表", "name": "图表作文（看图说话）",
    "scenario": "题目给柱状图/饼图/表格，让你描述数据并分析，如「大学生每月生活费统计」。",
    "mnemonic": "总趋势一句话，数字变化列两条，原因分析收个尾。",
    "est_minutes": 6,
    "structure": [
        {"title": "第一段 · 总述图表", "frames": [
            frame("The chart above shows that ____ has increased / decreased steadily from ____ to ____.",
                  "上图显示____从____到____一直在稳步上升/下降。"),
            frame("As is shown in the chart, the number of ____ rose by ____ percent.",
                  "如图所示，____的数量上升了百分之____。"),
        ]},
        {"title": "第二段 · 具体数据", "frames": [
            frame("To be specific, ____ accounted for ____ percent, while ____ only took up ____ percent.",
                  "具体来说，____占____%，而____只占____%。"),
        ]},
        {"title": "第三段 · 原因与结论", "frames": [
            frame("The reasons behind the trend are obvious. First, ____. Second, ____.",
                  "这一趋势背后的原因很明显。第一，____。第二，____。"),
        ]},
    ],
    "phrases": [
        phrase("as is shown in the chart", "如图所示"),
        phrase("account for", "占（比例）"),
        phrase("take up", "占（比例）"),
        phrase("increase / decrease steadily", "稳步上升 / 下降"),
        phrase("behind the trend", "趋势背后"),
    ],
    "sample": {
        "title": "Monthly Spending of College Students",
        "essay": "As is shown in the chart, the monthly spending of college students has increased steadily from 800 yuan in 2018 to 1500 yuan in 2023.\nTo be specific, food accounted for 45 percent of the total, while clothing took up 15 percent. Besides, study materials and entertainment each took up about 20 percent.\nThe reasons behind the trend are obvious. First, prices of daily goods have risen over the years. Second, students now spend more on entertainment and online shopping. Therefore, it is important for us to form a good habit of saving money.",
    },
    "practice": [
        P("____ is shown in the chart, the monthly spending has increased steadily.", "As", "如图所示，月支出一直在稳步上升。"),
        P("Food accounted ____ 45 percent of the total.", "for", "食物占总数的 45%。"),
        P("It is important for us to form a good habit of ____ money.", "saving", "对我们来说养成存钱的好习惯很重要。"),
    ],
})

SKILLS = []


# ---------- 汉译英 1 ----------
SKILLS.append({
    "id": 1, "category": "汉译英", "name": "主谓宾骨架法（先搭框架再填肉）",
    "mnemonic": "先找主谓宾，再挂定状补；中文语序先理清，英文框架马上有。",
    "est_minutes": 5,
    "points": [
        {"title": "第一步：抓主干（谁 + 做什么 + 什么）", "ex_en": "He will not rest until he knows the truth.",
         "ex_cn": "直到他知道真相，他才肯休息。", "note": "主干：He will not rest（他不肯休息）；until 从句是时间状语，挂到后面。"},
        {"title": "第二步：定状语位置", "ex_en": "We often have English classes in the classroom.",
         "ex_cn": "我们经常在教室里上英语课。", "note": "中文「在教室里」放动词前，英文习惯放句末（或句首）。"},
    ],
    "tips": ["英文一句话只有一个谓语：其他动词要么变 to do，要么变 doing。",
             "先写出简单句，再往里面加从句，不要一次想全。",
             "实在不会的难词，用简单词替换，先保句子正确。"],
    "practice": [
        P("他直到知道真相才肯休息。 He will not rest ____.", "until he knows the truth", ""),
        P("我们经常在教室里上英语课。 ____ in the classroom.", "We often have English classes", ""),
    ],
})

# ---------- 汉译英 2 ----------
SKILLS.append({
    "id": 2, "category": "汉译英", "name": "固定搭配优先（考的就是搭配）",
    "mnemonic": "看到中文先想搭配：期盼 look forward to，忍不住 can't help doing。",
    "est_minutes": 5,
    "points": [
        {"title": "期盼 / 期待", "ex_en": "I am looking forward to seeing you.",
         "ex_cn": "我期盼见到你。", "note": "look forward to 里的 to 是介词，后面接 doing！"},
        {"title": "忍不住做某事", "ex_en": "He couldn't help laughing at the joke.",
         "ex_cn": "他听了这个笑话忍不住大笑。", "note": "can't help doing sth = 忍不住做某事。"},
        {"title": "尽力而为", "ex_en": "Let's try our best to help others.",
         "ex_cn": "让我们尽力帮助别人。", "note": "try one's best to do sth = 尽力做某事。"},
    ],
    "tips": ["专升本翻译最爱考固定搭配：look forward to / can't help doing / be used to doing / be good at doing。",
             "介词后接动词一律用 doing：be interested in reading。",
             "遇到熟悉的搭配直接用，别自己造句子。"],
    "practice": [
        P("我们期盼见到你。 We are looking forward to ____ you.", "seeing", ""),
        P("他听了笑话忍不住大笑。 He couldn't ____ laughing at the joke.", "help", ""),
    ],
})

# ---------- 汉译英 3 ----------
SKILLS.append({
    "id": 3, "category": "汉译英", "name": "增词减词（英文补主语，中文删重复）",
    "mnemonic": "中文没主语英文补（it/we/you），中文重复词英文省。",
    "est_minutes": 5,
    "points": [
        {"title": "补主语（it 形式主语）", "ex_en": "It is important for us to learn English well.",
         "ex_cn": "学好英语对我们来说很重要。", "note": "中文无主语句用 It is + 形容词 + for sb + to do。"},
        {"title": "补主语（we/you 泛指）", "ex_en": "We should protect the environment.",
         "ex_cn": "应该保护环境。", "note": "中文省略主语，英文补上 we / people / one。"},
        {"title": "删重复（中文并列啰嗦词）", "ex_en": "He is tall, strong and kind.",
         "ex_cn": "他又高又壮又善良。", "note": "中文的「又…又…又…」，英文一个 and 搞定。"},
    ],
    "tips": ["看到中文「应该/必须/要」且没主语 → 补 we / people。",
             "看到「对某人来说很重要/必要」→ It is + adj + for sb + to do。",
             "中文里重复强调的词，英文能省就省，简洁才地道。"],
    "practice": [
        P("学好英语对我们来说很重要。 ____ is important for us to learn English well.", "It", ""),
        P("应该保护环境。 ____ should protect the environment.", "We", ""),
    ],
})

# ---------- 汉译英 4 ----------
SKILLS.append({
    "id": 4, "category": "汉译英", "name": "定语与状语语序（修饰语搬家）",
    "mnemonic": "中文形容词放名词前，英文短语/从句要放到名词后。",
    "est_minutes": 6,
    "points": [
        {"title": "定语从句后置", "ex_en": "The girl who is singing is my sister.",
         "ex_cn": "正在唱歌的那个女孩是我妹妹。", "note": "中文「正在唱歌的」放前，英文 who 从句放后。"},
        {"title": "介词短语后置", "ex_en": "The book on the desk is mine.",
         "ex_cn": "桌子上的那本书是我的。", "note": "中文「桌子上的」在前，英文 on the desk 放后。"},
        {"title": "时间地点顺序：小在前大在后", "ex_en": "We have a meeting at 8 a.m. on Monday in Room 201.",
         "ex_cn": "我们周一早上八点在 201 教室开会。", "note": "英文时间顺序：点→天→月→年，地点：小→大。"},
    ],
    "tips": ["翻译带「的」的定语时，先判断是词还是句子：词→放名词前；短语/从句→放名词后。",
             "时间地点状语：中文大→小，英文小→大。",
             "定语从句不会写，就用介词短语或形容词凑合，先保通顺。"],
    "practice": [
        P("正在唱歌的那个女孩是我妹妹。 The girl ____ is my sister.", "who is singing", ""),
        P("我们周一早上八点在 201 教室开会。 We have a meeting ____.", "at 8 a.m. on Monday in Room 201", ""),
    ],
})

# ---------- 汉译英 5 ----------
SKILLS.append({
    "id": 5, "category": "汉译英", "name": "时态语态判断（标志词定时态）",
    "mnemonic": "昨天用过去，now 用进行，已经/自从用完成；被字句用被动。",
    "est_minutes": 5,
    "points": [
        {"title": "一般过去时", "ex_en": "The bridge was built in 2000.",
         "ex_cn": "这座桥建于 2000 年。", "note": "in 2000 + 被字句 → was built（一般过去被动）。"},
        {"title": "现在完成时", "ex_en": "He has lived here for ten years.",
         "ex_cn": "他已经在这里住了十年。", "note": "for + 时间段 / since + 时间点 → 现在完成 have/has done。"},
        {"title": "被动语态", "ex_en": "English is spoken in many countries.",
         "ex_cn": "很多国家说英语。", "note": "中文「被/由/为」或主语是承受者 → 被动 be + done。"},
    ],
    "tips": ["找时间标志词：ago/昨天→过去；now/正在→进行；already/since/for→完成。",
             "中文「被、由、受到」→ 英文被动 be done。",
             "时态拿不准时，用一般现在时保底，语法错误最少。"],
    "practice": [
        P("这座桥建于 2000 年。 The bridge ____ in 2000.", "was built", ""),
        P("他已经在这里住了十年。 He has ____ here for ten years.", "lived", ""),
    ],
})


# ---------- 英译汉 6 ----------
SKILLS.append({
    "id": 6, "category": "英译汉", "name": "词义选择（一词多义看语境）",
    "mnemonic": "单词意思别死记，放进句子再决定。",
    "est_minutes": 5,
    "points": [
        {"title": "bank：银行 / 河岸", "ex_en": "We sat on the bank of the river.",
         "ex_cn": "我们坐在河岸上。", "note": "of the river 提示 bank 是「岸」不是「银行」。"},
        {"title": "develop：发展 / 冲洗（胶卷）", "ex_en": "He developed the photos by himself.",
         "ex_cn": "他自己冲洗了照片。", "note": "photos 提示 develop 是「冲洗」，不是「发展」。"},
        {"title": "last：最后 / 持续", "ex_en": "The meeting lasted two hours.",
         "ex_cn": "会议持续了两个小时。", "note": "lasted + 时间 → 「持续」。"},
    ],
    "tips": ["遇到熟词生义，先看它前后搭配的词（collocation）。",
             "实在不确定，选最通顺的中文意思。",
             "名词复数/动词时态会提示词性，先定词性再定意思。"],
    "practice": [
        P("把「We sat on the bank of the river」中 bank 译成：____", "河岸", ""),
        P("把「The meeting lasted two hours」中 last 译成：____", "持续", ""),
    ],
})

# ---------- 英译汉 7 ----------
SKILLS.append({
    "id": 7, "category": "英译汉", "name": "词性转换（英文名词→中文动词）",
    "mnemonic": "英文喜欢名词，中文喜欢动词，翻不动就转词性。",
    "est_minutes": 5,
    "points": [
        {"title": "名词 → 动词", "ex_en": "His success made his parents happy.",
         "ex_cn": "他成功了，父母很高兴。", "note": "success（名词）译成中文动词「成功」，更顺口。"},
        {"title": "介词短语 → 动词", "ex_en": "He is in trouble now.",
         "ex_cn": "他现在遇到了麻烦。", "note": "in trouble 译成「遇到麻烦」，别译成「在麻烦里」。"},
        {"title": "形容词 → 动词", "ex_en": "We are sure of winning the game.",
         "ex_cn": "我们有把握赢得比赛。", "note": "sure of 译成「有把握」。"},
    ],
    "tips": ["中文一句话往往只有一个动词，其他英文名词/介词要「动词化」。",
             "英文的抽象名词（success, development, importance）常译成中文动词。",
             "译完读一遍，看是不是人话。"],
    "practice": [
        P("把「His success made his parents happy」中的 success 译成：____", "成功（他成功了）", ""),
        P("把「He is in trouble now」译成中文：____", "他现在遇到了麻烦。", ""),
    ],
})

# ---------- 英译汉 8 ----------
SKILLS.append({
    "id": 8, "category": "英译汉", "name": "拆分长句（从句切成短句）",
    "mnemonic": "长句先找连词断句，再按时间顺序排成中文短句。",
    "est_minutes": 6,
    "points": [
        {"title": "定语从句拆开", "ex_en": "The house, which we bought last year, is very beautiful.",
         "ex_cn": "这栋房子非常漂亮，是我们去年买的。", "note": "把 which 从句单独译成一句，放主句后面。"},
        {"title": "结果状语从句", "ex_en": "He was so tired that he fell asleep at once.",
         "ex_cn": "他太累了，一下子就睡着了。", "note": "so...that... 译成「太……以至于……」或直接断开。"},
        {"title": "多从句长句", "ex_en": "When I got home, I found that my mother had cooked dinner for me.",
         "ex_cn": "我到家时发现，妈妈已经为我做好了晚饭。", "note": "按时间顺序：到家→发现→做好了饭。"},
    ],
    "tips": ["先找引导词（when/which/that/because…）把句子切成小块。",
             "每小块单独译，再按中文习惯排序。",
             "英文一句话→中文可以拆成两三句，只要通顺。"],
    "practice": [
        P("把「He was so tired that he fell asleep at once」译成中文：____", "他太累了，一下子就睡着了。", ""),
    ],
})

# ---------- 英译汉 9 ----------
SKILLS.append({
    "id": 9, "category": "英译汉", "name": "被动与形式主语处理",
    "mnemonic": "英文爱被动，中文爱主动；it is said that 译成「据说」。",
    "est_minutes": 5,
    "points": [
        {"title": "被动 → 主动（补主语）", "ex_en": "English is spoken in many countries.",
         "ex_cn": "很多国家都说英语。", "note": "中文不习惯「英语被说」，改成「很多国家说英语」。"},
        {"title": "It is said that...", "ex_en": "It is said that he will come tomorrow.",
         "ex_cn": "据说他明天会来。", "note": "it is said/reported/believed that → 据说/据报道/人们认为。"},
        {"title": "It is + adj + that", "ex_en": "It is necessary that we should study hard.",
         "ex_cn": "我们必须努力学习。", "note": "It is necessary that... → 有必要…… / 必须……。"},
    ],
    "tips": ["中文里「被」字要少用，能用主动就说主动。",
             "it is said / reported / believed that 直接译成固定说法。",
             "无主语句（it is necessary that...）译成「必须/有必要」。"],
    "practice": [
        P("把「It is said that he will come tomorrow」译成中文：____", "据说他明天会来。", ""),
        P("把「English is spoken in many countries」译成中文：____", "很多国家都说英语。", ""),
    ],
})

# ---------- 英译汉 10 ----------
SKILLS.append({
    "id": 10, "category": "英译汉", "name": "增补与省略（补主语、省啰嗦）",
    "mnemonic": "英文省略的中文补上，英文重复的中文省掉。",
    "est_minutes": 5,
    "points": [
        {"title": "补出省略部分", "ex_en": "I like tea and she (likes) coffee.",
         "ex_cn": "我喜欢茶，她喜欢咖啡。", "note": "英文省略了 likes，中文要补上，不然不通顺。"},
        {"title": "省掉啰嗦词", "ex_en": "The reason why he was late is that he missed the bus.",
         "ex_cn": "他迟到的原因是他错过了公交。", "note": "why 不译，中文「的原因」已包含这层意思。"},
        {"title": "补连接词", "ex_en": "He was tired, so he went to bed early.",
         "ex_cn": "他累了，所以早早就睡了。", "note": "so 要译出「所以」，保持逻辑清晰。"},
    ],
    "tips": ["英文省略的动词/名词，中文要补全。",
             "中文里不需要的英文虚词（如 why、冠词）可以不译。",
             "译完通读，逻辑不通就补连接词。"],
    "practice": [
        P("把「He was tired, so he went to bed early」译成中文：____", "他累了，所以早早就睡了。", ""),
    ],
})

OUT_T.write_text(json.dumps({"templates": TEMPLATES}, ensure_ascii=False, indent=2), encoding="utf-8")
OUT_S.write_text(json.dumps({"skills": SKILLS}, ensure_ascii=False, indent=2), encoding="utf-8")
print("templates:", len(TEMPLATES), "->", OUT_T)
print("skills:", len(SKILLS), "->", OUT_S)

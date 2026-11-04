# -*- coding: utf-8 -*-
"""刘晓燕式作文提分数据：单词升级表 + 万能句型库 + 长难句拆解（写入 app/data）。"""
import json
from pathlib import Path

DATA = Path(r"D:\远程传输\VocaFlash\backend\app\data")

UPGRADES = [
    ("good", "beneficial / advantageous", "好的 → 有益的", "Regular exercise is beneficial to health. 规律运动有益健康。"),
    ("bad", "harmful / detrimental", "坏的 → 有害的", "Smoking is harmful to your health. 吸烟有害健康。"),
    ("important", "vital / crucial / significant", "重要 → 至关重要", "Education plays a vital role in our life. 教育在生活中至关重要。"),
    ("big", "enormous / considerable", "大 → 巨大的", "The project has an enormous impact. 这个项目影响巨大。"),
    ("small", "tiny / minor", "小 → 微小的", "A minor mistake can cause trouble. 小错误也会惹麻烦。"),
    ("many", "a large number of / numerous", "许多 → 大量的", "Numerous students take part in it. 许多学生参与其中。"),
    ("more and more", "increasingly", "越来越多 → 日益", "The Internet is increasingly important. 互联网日益重要。"),
    ("very", "extremely / remarkably", "非常 → 极其", "The result is extremely satisfying. 结果极其令人满意。"),
    ("happy", "delighted / joyful", "开心 → 欣喜的", "I am delighted to hear the news. 听到消息我很欣喜。"),
    ("sad", "depressed / sorrowful", "难过 → 沮丧的", "He felt depressed about the failure. 他为失败感到沮丧。"),
    ("angry", "furious / annoyed", "生气 → 愤怒的", "She was furious with the delay. 她对延误非常愤怒。"),
    ("tired", "exhausted / worn out", "累 → 精疲力竭", "After work I was exhausted. 下班后我精疲力竭。"),
    ("help", "assist / support", "帮助 → 协助", "We should assist those in need. 我们应帮助有需要的人。"),
    ("buy", "purchase", "买 → 购买", "I purchased a new laptop. 我买了一台新笔记本电脑。"),
    ("use", "utilize / employ", "用 → 利用", "We should utilize time wisely. 我们应善用时间。"),
    ("get", "obtain / acquire", "得到 → 获得", "He obtained a good job. 他得到了一份好工作。"),
    ("think", "consider / hold the view", "想 → 认为", "I hold the view that practice matters. 我认为实践很重要。"),
    ("show", "demonstrate / indicate", "显示 → 表明", "The data indicates a clear trend. 数据表明了一个明显的趋势。"),
    ("like", "be fond of / be keen on", "喜欢 → 喜爱", "I am fond of reading. 我喜欢读书。"),
    ("dislike", "be tired of / be fed up with", "讨厌 → 厌倦", "I am tired of waiting. 我等得不耐烦了。"),
    ("try", "make an effort to / endeavor to", "尝试 → 努力", "We should endeavor to improve. 我们应努力改进。"),
    ("finish", "accomplish / complete", "完成 → 达成", "She accomplished the task on time. 她按时完成了任务。"),
    ("begin", "commence / set out to", "开始 → 着手", "He set out to write the report. 他开始写报告。"),
    ("end", "conclude / come to an end", "结束 → 告一段落", "The meeting concluded successfully. 会议圆满结束。"),
    ("choose", "select / opt for", "选择 → 挑选", "You can opt for a better plan. 你可以选择更好的方案。"),
    ("problem", "issue / challenge", "问题 → 挑战", "We face many challenges today. 我们今天面临许多挑战。"),
    ("way", "approach / method", "方法 → 途径", "This is an effective approach. 这是一个有效的方法。"),
    ("result", "outcome / consequence", "结果 → 后果", "The outcome was beyond expectation. 结果出乎意料。"),
    ("reason", "cause / factor", "原因 → 因素", "Many factors lead to this result. 许多因素导致了这一结果。"),
    ("idea", "viewpoint / perspective", "想法 → 观点", "From my perspective, it is wise. 在我看来这是明智的。"),
    ("people", "individuals / citizens", "人们 → 个体", "Individuals should take responsibility. 个人应承担责任。"),
    ("child", "the younger generation", "孩子 → 年轻一代", "The younger generation needs guidance. 年轻一代需要引导。"),
    ("place", "location / spot", "地方 → 地点", "This is a perfect spot for rest. 这是休息的好地方。"),
    ("job", "career / occupation", "工作 → 职业", "She has a promising career. 她有前途光明的职业。"),
    ("money", "funds / resources", "钱 → 资金", "We need more funds for education. 我们需要更多教育资金。"),
    ("time", "the present moment / nowadays", "时间 → 当下", "Nowadays people live faster. 如今人们生活节奏更快。"),
    ("now", "at present / currently", "现在 → 目前", "Currently, the situation is changing. 目前形势正在变化。"),
    ("before", "previously / in the past", "以前 → 过去", "Previously, life was simpler. 过去生活更简单。"),
    ("soon", "in the near future", "很快 → 不久的将来", "We will see changes in the near future. 不久的将来我们会看到变化。"),
    ("always", "constantly / without exception", "总是 → 始终", "She constantly improves herself. 她始终在提升自己。"),
    ("often", "frequently / regularly", "经常 → 频繁地", "He regularly reviews his notes. 他经常复习笔记。"),
    ("hard", "diligently / with great effort", "努力 → 勤奋地", "She works diligently every day. 她每天勤奋工作。"),
    ("carefully", "with great care / meticulously", "仔细 → 一丝不苟地", "He checked the report meticulously. 他一丝不苟地检查报告。"),
    ("clearly", "obviously / evidently", "清楚地 → 显然", "Obviously, this needs attention. 显然这需要关注。"),
    ("slowly", "gradually / step by step", "慢慢地 → 逐渐", "The city is gradually changing. 城市在逐渐变化。"),
    ("quickly", "rapidly / at a fast pace", "快地 → 迅速地", "The industry is developing rapidly. 该行业正在迅速发展。"),
    ("a lot of", "a considerable amount of", "大量 → 相当多", "It takes a considerable amount of time. 这需要相当多的时间。"),
    ("rich", "wealthy / well-off", "富有的 → 富裕的", "The wealthy should help the poor. 富人应帮助穷人。"),
    ("poor", "needy / underprivileged", "贫穷的 → 贫困的", "We should care for the underprivileged. 我们应关心贫困者。"),
    ("beautiful", "gorgeous / splendid", "漂亮 → 绚丽的", "The view is absolutely splendid. 景色壮丽极了。"),
    ("delicious", "tasty / appetizing", "好吃 → 美味的", "The dish is very appetizing. 这道菜很开胃。"),
    ("easy", "effortless / simple", "容易 → 轻松的", "It is not an effortless task. 这不是轻松的任务。"),
    ("difficult", "challenging / demanding", "难 → 有挑战性的", "It is a challenging task. 这是一项有挑战的任务。"),
    ("interesting", "fascinating / appealing", "有趣 → 迷人的", "The story is fascinating. 这个故事引人入胜。"),
    ("boring", "dull / monotonous", "无聊 → 单调的", "The lecture was monotonous. 讲座很单调。"),
    ("useful", "valuable / beneficial", "有用 → 有价值的", "This book is valuable for study. 这本书对学习很有价值。"),
    ("famous", "well-known / renowned", "有名 → 著名的", "He is a renowned expert. 他是著名专家。"),
    ("careful", "cautious / prudent", "小心 → 谨慎的", "Be prudent with your decisions. 做决定要谨慎。"),
    ("certain", "definite / assured", "确定 → 肯定的", "There is no definite answer. 没有确定的答案。"),
    ("different", "various / diverse", "不同 → 多样的", "People have diverse opinions. 人们意见多样。"),
]

SENTENCES = [
    {"id": "open1", "cat": "开头·引出", "name": "万能引出话题句", "en": "Recently, the issue of ... has aroused wide concern.", "cn": "近来，……的问题引起了广泛关注。", "use": "作文第一句，填主题词即可", "score": "高分亮点：arouse wide concern 比 cause attention 高级"},
    {"id": "open2", "cat": "开头·现象", "name": "现象描述句", "en": "It is commonly believed that ... plays an increasingly important role in our daily life.", "cn": "人们普遍认为，……在我们的日常生活中扮演着越来越重要的角色。", "use": "开头描述现象/重要性", "score": "被动+状语，句式高级"},
    {"id": "open3", "cat": "开头·图表", "name": "图表描述句", "en": "As is shown in the chart, the number of ... has risen steadily over the past few years.", "cn": "如图所示，……的数量在过去几年稳步上升。", "use": "图表作文第一段", "score": "as is shown 是标准图表句型"},
    {"id": "body1", "cat": "主体·原因", "name": "万能原因句", "en": "There are several reasons for this phenomenon. To begin with, ...; besides, ...", "cn": "造成这一现象有几个原因。首先……；此外……", "use": "主体段第一句引出原因", "score": "there be + to begin with/besides 结构清晰"},
    {"id": "body2", "cat": "主体·影响", "name": "影响分析句", "en": "It has both positive and negative effects on our life.", "cn": "它给我们的生活带来积极和消极两方面的影响。", "use": "分析利弊", "score": "both...and 平衡句"},
    {"id": "body3", "cat": "主体·举例", "name": "万能举例句", "en": "Take ... as an example, ...", "cn": "以……为例，……", "use": "论证举例", "score": "短小有力，衔接自然"},
    {"id": "body4", "cat": "主体·递进", "name": "递进强调句", "en": "What's more, ...; in addition, ...", "cn": "而且……；此外……", "use": "补充第二个论点", "score": "what's more / in addition 加分衔接词"},
    {"id": "body5", "cat": "主体·对比", "name": "对比转折句", "en": "However, every coin has two sides. On the one hand, ...; on the other hand, ...", "cn": "然而，凡事都有两面。一方面……；另一方面……", "use": "转折到另一面", "score": "on the one hand...on the other hand 经典对比"},
    {"id": "body6", "cat": "主体·让步", "name": "让步观点句", "en": "Although it has some drawbacks, the advantages far outweigh the disadvantages.", "cn": "尽管它有一些缺点，但优点远大于缺点。", "use": "先让步再立论", "score": "although 从句 + far outweigh 高分词"},
    {"id": "end1", "cat": "结尾·总结", "name": "万能总结句", "en": "In conclusion, it is high time that we took effective measures to deal with the problem.", "cn": "总之，现在是我们采取有效措施解决这个问题的时候了。", "use": "结尾总结+呼吁", "score": "it is high time that + 虚拟语气（加分项）"},
    {"id": "end2", "cat": "结尾·建议", "name": "建议措施句", "en": "Only in this way can we create a better future.", "cn": "只有这样，我们才能创造更美好的未来。", "use": "结尾收尾", "score": "only+状语倒装（加分项）"},
    {"id": "end3", "cat": "结尾·展望", "name": "展望未来句", "en": "I am firmly convinced that our life will become better and better.", "cn": "我坚信我们的生活将越来越好。", "use": "结尾展望", "score": "be convinced that 比 think 高级"},
    {"id": "opinion1", "cat": "观点·个人", "name": "个人观点句", "en": "As far as I am concerned, ...", "cn": "就我而言，……", "use": "表达个人观点", "score": "标准个人观点句"},
    {"id": "opinion2", "cat": "观点·强调", "name": "强调重要性句", "en": "It is ... that really matters in our life.", "cn": "在我们的生活中，真正重要的是……。", "use": "强调观点", "score": "强调句型 It is...that"},
    {"id": "opinion3", "cat": "观点·相信", "name": "坚持信念句", "en": "Nothing is more important than ... in our daily life.", "cn": "在我们的日常生活中，没有什么比……更重要。", "use": "强调重要性", "score": "否定比较级表最高级（加分项）"},
    {"id": "link1", "cat": "衔接·通用", "name": "万能过渡句", "en": "It goes without saying that ...", "cn": "不言而喻，……", "use": "段间过渡", "score": "it goes without saying 地道表达"},
    {"id": "link2", "cat": "衔接·转折", "name": "转折过渡句", "en": "Nevertheless, we should not turn a blind eye to ...", "cn": "然而，我们不应忽视……", "use": "转折到问题面", "score": "turn a blind eye to 高级短语"},
    {"id": "link3", "cat": "衔接·强调", "name": "数据/事实过渡句", "en": "According to a recent survey, ...", "cn": "根据最近的一项调查，……", "use": "引出数据/事实", "score": "survey 数据句显得有依据"},
]

LONG_SENTENCES = [
    {"id": 1, "level": "入门", "sentence": "The boy who is standing under the tree is my best friend, and he has helped me a lot since we met in middle school.",
     "cn": "站在树下的那个男孩是我最好的朋友，自从我们在初中认识以来他帮了我很多。",
     "stem": "The boy is my best friend, and he has helped me a lot.",
     "parts": [
        {"role": "主句1", "en": "The boy who is standing under the tree is my best friend", "cn": "站在树下的那个男孩是我最好的朋友", "point": "who 引导定语从句修饰 the boy"},
        {"role": "并列句", "en": "and he has helped me a lot", "cn": "而且他帮了我很多", "point": "and 连接两个并列分句"},
        {"role": "时间状语从句", "en": "since we met in middle school", "cn": "自从我们在初中认识以来", "point": "since + 过去式 = 现在完成的时间起点"}
     ],
     "points": ["定语从句(who)", "并列连词(and)", "现在完成时+since"]},
    {"id": 2, "level": "入门", "sentence": "Although it was raining heavily, the students still went to school on time, because they knew the importance of learning.",
     "cn": "虽然雨下得很大，学生们仍然按时到校，因为他们知道学习的重要性。",
     "stem": "The students still went to school on time.",
     "parts": [
        {"role": "让步状语从句", "en": "Although it was raining heavily", "cn": "虽然雨下得很大", "point": "although 表让步，不与 but 连用"},
        {"role": "主句", "en": "the students still went to school on time", "cn": "学生们仍然按时到校", "point": "still 加强语气"},
        {"role": "原因状语从句", "en": "because they knew the importance of learning", "cn": "因为他们知道学习的重要性", "point": "because 表原因"}
     ],
     "points": ["让步状语从句(although)", "原因状语从句(because)"]},
    {"id": 3, "level": "入门", "sentence": "If you want to succeed in the exam, you should not only study hard but also learn from your mistakes.",
     "cn": "如果你想在考试中成功，你不仅要努力学习，还要从错误中学习。",
     "stem": "You should not only study hard but also learn from your mistakes.",
     "parts": [
        {"role": "条件状语从句", "en": "If you want to succeed in the exam", "cn": "如果你想在考试中成功", "point": "if 条件句"},
        {"role": "主句", "en": "you should not only study hard but also learn from your mistakes", "cn": "你不仅要努力学习，还要从错误中学习", "point": "not only...but also 并列结构"}
     ],
     "points": ["条件状语从句(if)", "not only...but also"]},
    {"id": 4, "level": "初级", "sentence": "The reason why he failed in the exam was that he had spent too much time playing computer games.",
     "cn": "他考试失败的原因是他花了太多时间玩电脑游戏。",
     "stem": "The reason was that he had spent too much time playing computer games.",
     "parts": [
        {"role": "定语从句", "en": "why he failed in the exam", "cn": "他考试失败", "point": "why 引导定语从句修饰 the reason"},
        {"role": "表语从句", "en": "that he had spent too much time playing computer games", "cn": "是他花了太多时间玩电脑游戏", "point": "that 引导表语从句，spend time doing"},
        {"role": "过去完成时", "en": "had spent", "cn": "已经花费", "point": "had done 过去的过去"}
     ],
     "points": ["定语从句(why)", "表语从句(that)", "spend time doing"]},
    {"id": 5, "level": "初级", "sentence": "It is well known that English plays an important role in our daily life, so we should do our best to learn it well.",
     "cn": "众所周知，英语在我们的日常生活中扮演着重要角色，所以我们应该尽最大努力学好它。",
     "stem": "English plays an important role in our daily life, so we should do our best to learn it well.",
     "parts": [
        {"role": "形式主语", "en": "It is well known that English plays an important role", "cn": "众所周知英语扮演重要角色", "point": "it 形式主语 + that 主语从句"},
        {"role": "结果并列句", "en": "so we should do our best to learn it well", "cn": "所以我们应尽最大努力学好它", "point": "so 表结果，do one's best to do"}
     ],
     "points": ["形式主语(it is...that)", "结果连词(so)"]},
    {"id": 6, "level": "初级", "sentence": "Only when we realize the importance of health can we live a happy and meaningful life.",
     "cn": "只有当我们意识到健康的重要性，我们才能过上幸福而有意义的生活。",
     "stem": "We can live a happy and meaningful life when we realize the importance of health.",
     "parts": [
        {"role": "only+状语从句", "en": "Only when we realize the importance of health", "cn": "只有当我们意识到健康的重要性", "point": "only+when 从句"},
        {"role": "主句（部分倒装）", "en": "can we live a happy and meaningful life", "cn": "我们才能过上幸福而有意义的生活", "point": "can 提到主语前 = 部分倒装"}
     ],
     "points": ["only+状语倒装"]},
    {"id": 7, "level": "初级", "sentence": "The more books we read, the more knowledge we can gain, which will benefit us throughout our lives.",
     "cn": "我们读的书越多，获得的知识就越多，这将使我们终身受益。",
     "stem": "The more books we read, the more knowledge we can gain.",
     "parts": [
        {"role": "比较结构", "en": "The more books we read, the more knowledge we can gain", "cn": "读的书越多，获得的知识就越多", "point": "the more...the more 越…越…"},
        {"role": "非限制性定语从句", "en": "which will benefit us throughout our lives", "cn": "这将使我们终身受益", "point": "which 指代整个主句"}
     ],
     "points": ["the+比较级,the+比较级", "非限制性定语从句(which)"]},
    {"id": 8, "level": "中级", "sentence": "What impressed me most was that he managed to finish the task without any help from others.",
     "cn": "最让我印象深刻的是，他设法在没有任何人帮助的情况下完成了任务。",
     "stem": "What impressed me most was that he managed to finish the task.",
     "parts": [
        {"role": "主语从句", "en": "What impressed me most", "cn": "最让我印象深刻的", "point": "what 引导主语从句做主语"},
        {"role": "表语从句", "en": "that he managed to finish the task", "cn": "是他设法完成了任务", "point": "that 表语从句"},
        {"role": "介词短语", "en": "without any help from others", "cn": "没有别人的任何帮助", "point": "without + 名词短语做方式状语"}
     ],
     "points": ["主语从句(what)", "表语从句(that)", "manage to do"]},
    {"id": 9, "level": "中级", "sentence": "As is known to all, the environment is being destroyed by human activities, so it is high time that we took action to protect it.",
     "cn": "众所周知，环境正被人类活动破坏，所以现在是我们采取行动保护它的时候了。",
     "stem": "The environment is being destroyed by human activities, so it is high time that we took action to protect it.",
     "parts": [
        {"role": "非限制性定语从句", "en": "As is known to all", "cn": "众所周知", "point": "as 引导的非限制性定语从句"},
        {"role": "主句（被动+进行）", "en": "the environment is being destroyed", "cn": "环境正被破坏", "point": "is being done 被动进行时"},
        {"role": "虚拟语气", "en": "it is high time that we took action", "cn": "是时候我们采取行动了", "point": "it is high time that + 过去式(虚拟)"}
     ],
     "points": ["as 非限制性定语从句", "被动进行时(is being done)", "it is high time 虚拟"]},
    {"id": 10, "level": "中级", "sentence": "No matter how difficult the task is, we should never give up, because persistence is the key to success.",
     "cn": "无论任务多么困难，我们都不应放弃，因为坚持是成功的关键。",
     "stem": "We should never give up.",
     "parts": [
        {"role": "让步状语从句", "en": "No matter how difficult the task is", "cn": "无论任务多么困难", "point": "no matter how + 形容词 + 主语 + 谓语"},
        {"role": "主句", "en": "we should never give up", "cn": "我们不应放弃", "point": "never 表否定强调"},
        {"role": "原因状语从句", "en": "because persistence is the key to success", "cn": "因为坚持是成功的关键", "point": "the key to 后接名词"}
     ],
     "points": ["no matter how 让步", "the key to + 名词"]},
    {"id": 11, "level": "中级", "sentence": "It was not until he explained it again that I understood what he really meant.",
     "cn": "直到他又解释了一遍，我才明白他真正的意思。",
     "stem": "I understood what he really meant after he explained it again.",
     "parts": [
        {"role": "强调句型", "en": "It was not until he explained it again that", "cn": "直到他又解释了一遍才", "point": "It was not until...that 强调句"},
        {"role": "宾语从句", "en": "what he really meant", "cn": "他真正的意思", "point": "what 引导宾语从句"}
     ],
     "points": ["强调句(not until)", "宾语从句(what)"]},
    {"id": 12, "level": "高级", "sentence": "Had I realized the value of time earlier, I would have achieved much more in my studies.",
     "cn": "如果我早点意识到时间的价值，我本可以在学业上取得更大的成就。",
     "stem": "If I had realized the value of time earlier, I would have achieved much more.",
     "parts": [
        {"role": "虚拟条件句（倒装省略if）", "en": "Had I realized the value of time earlier", "cn": "如果我早点意识到时间的价值", "point": "Had I done = If I had done（与过去相反的虚拟）"},
        {"role": "虚拟主句", "en": "I would have achieved much more", "cn": "我本可以取得更大的成就", "point": "would have done 对过去的虚拟"}
     ],
     "points": ["虚拟语气(与过去相反)", "省略if倒装(Had I done)"]},
]

(DATA / "essay_word_upgrades.json").write_text(
    json.dumps({"upgrades": [{"common": c, "advanced": a, "zh": z, "example": e} for c, a, z, e in UPGRADES]},
               ensure_ascii=False, indent=1), encoding="utf-8")
(DATA / "essay_universal_sentences.json").write_text(
    json.dumps({"sentences": SENTENCES}, ensure_ascii=False, indent=1), encoding="utf-8")
(DATA / "long_sentences.json").write_text(
    json.dumps({"sentences": LONG_SENTENCES}, ensure_ascii=False, indent=1), encoding="utf-8")
print("upgrades:", len(UPGRADES), "| sentences:", len(SENTENCES), "| long:", len(LONG_SENTENCES))
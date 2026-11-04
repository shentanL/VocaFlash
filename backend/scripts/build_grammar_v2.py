# -*- coding: utf-8 -*-
"""语法教程 v2：结构化内容（公式 + 分节规则 + 高亮例句 + 考点 + 坑 + 常见错误 + 自测）。
面向 ADHD：公式一眼看懂骨架，例句标出"在练哪个结构"，错误对照一眼记住。
"""
import json
import shutil
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "app" / "data" / "grammar_tutorials.json"

# 保留原 content 供旧渲染兜底；新增 sections 等结构化字段
V2 = [
{
 "id": 1, "title": "词类与句子成分：8 大词性 5 分钟入门", "category": "词法入门",
 "level": "入门", "est_minutes": 6, "tags": ["词性", "零基础", "句子成分"], "cefr": "A1",
 "formula": "名(谁/什么) + 动(做什么) + 形/副(怎么样) → 一句话 = 主语 + 谓语",
 "sections": [
  {"t": "先记住一句总公式", "rule": "英语句子永远围绕动词转：谁(主语) + 做什么(谓语)。其余词性都是给这两个加料。",
   "examples": [
    {"en": "The cat sleeps.", "cn": "猫在睡觉。", "hl": ["cat", "sleeps"], "note": "主语 the cat + 谓语 sleeps，最短完整句"},
    {"en": "She runs fast.", "cn": "她跑得很快。", "hl": ["She", "runs", "fast"], "note": "主语+谓语+副词 fast 加细节"}
   ]},
  {"t": "名词 = 名字（人/物/地/想法）", "rule": "回答 who/what，常做主语或宾语。",
   "examples": [
    {"en": "I have a cat.", "cn": "我有一只猫。", "hl": ["cat"], "note": "cat 是宾语（被拥有的东西）"},
    {"en": "Beijing is big.", "cn": "北京很大。", "hl": ["Beijing"], "note": "Beijing 是主语"}
   ]},
  {"t": "动词 = 动作或状态（一句话的灵魂）", "rule": "没有动词就不是句子。be/do/have 也是动词。",
   "examples": [
    {"en": "She runs fast.", "cn": "她跑得很快。", "hl": ["runs"], "note": "runs 是动作动词"},
    {"en": "I like music.", "cn": "我喜欢音乐。", "hl": ["like"], "note": "like 是状态动词（情感）"}
   ]},
  {"t": "形容词 = 给名词化妆；副词 = 给动词/形容词加细节", "rule": "形容词回答“什么样的”；副词常以 -ly 结尾，回答“怎样/多程度”。",
   "examples": [
    {"en": "a cute dog", "cn": "一只可爱的狗", "hl": ["cute"], "note": "cute 修饰名词 dog"},
    {"en": "The movie is funny.", "cn": "这部电影很有趣。", "hl": ["funny"], "note": "be + 形容词做表语"},
    {"en": "He speaks loudly.", "cn": "他说话很大声。", "hl": ["loudly"], "note": "loudly 修饰动词 speaks"}
   ]},
  {"t": "代词/介词/连词/冠词 = 替身、小桥、胶水、小帽子", "rule": "代词避免重复；介词表位置时间；连词连接；冠词限定名词。",
   "examples": [
    {"en": "Tom is my friend. He is kind.", "cn": "汤姆是我的朋友。他很善良。", "hl": ["He"], "note": "He 代指 Tom，避免重复"},
    {"en": "The book is on the desk.", "cn": "书在桌子上。", "hl": ["on"], "note": "on 是表位置的介词"},
    {"en": "I like tea and coffee.", "cn": "我喜欢茶和咖啡。", "hl": ["and"], "note": "and 是连词"},
    {"en": "the sun", "cn": "太阳", "hl": ["the"], "note": "the 特指唯一的太阳"}
   ]}
 ],
 "pitfalls": ["同一个词能身兼数职：like 可以是动词“喜欢”，也可以是介词“像”。", "副词不都是 -ly 结尾：fast, well, hard 本身就有副词用法。"],
 "mistakes": [
  {"wrong": "She run fast.", "right": "She runs fast.", "why": "三单主语 she 后动词要加 s。"},
  {"wrong": "I very like it.", "right": "I like it very much.", "why": "very 不能直接修饰动词，要用 very much 放句尾。"}
 ],
 "selfcheck": [
  {"q": "He quickly opened the door. 中 quickly 是什么词性？", "a": "副词", "why": "修饰动词 opened，表方式。"},
  {"q": "My sister is a doctor. 中 sister 做什么成分？", "a": "主语", "why": "整句话在说 sister 是什么。"}
 ],
 "source": "浙江专升本考纲·第一章 + VocaFlash ADHD 结构化重写"},
{
 "id": 2, "title": "句子种类：4 种用途 + 3 种结构", "category": "词法入门",
 "level": "入门", "est_minutes": 6, "tags": ["句子", "疑问句", "复合句"], "cefr": "A2",
 "formula": "用途4种：陈述/疑问/祈使/感叹 · 结构3种：简单/并列/复合",
 "sections": [
  {"t": "按用途分 4 种", "rule": "陈述=说事；疑问=提问；祈使=命令/请求；感叹=表情绪。",
   "examples": [
    {"en": "I like English.", "cn": "我喜欢英语。", "hl": [], "note": "陈述句，句号结尾"},
    {"en": "Do you like English?", "cn": "你喜欢英语吗？", "hl": ["Do"], "note": "一般疑问句，Do 开头"},
    {"en": "Open the door, please.", "cn": "请开门。", "hl": ["Open"], "note": "祈使句，动词原形开头"},
    {"en": "What a nice day!", "cn": "今天天气真好！", "hl": ["What"], "note": "感叹句，What 开头"}
   ]},
  {"t": "按结构分 3 种", "rule": "简单句=一套主谓；并列句=and/but/or 连接；复合句=主句+从句。",
   "examples": [
    {"en": "I study English.", "cn": "我学英语。", "hl": [], "note": "简单句：一套主谓"},
    {"en": "I like tea but he likes coffee.", "cn": "我喜欢茶但他喜欢咖啡。", "hl": ["but"], "note": "并列句：but 连接两个句子"},
    {"en": "I know that he is right.", "cn": "我知道他是对的。", "hl": ["that"], "note": "复合句：that 引导宾语从句"}
   ]},
  {"t": "一般疑问句 & 特殊疑问句", "rule": "一般疑问：be/助动词/情态提前，yes/no 回答；特殊疑问：疑问词开头。",
   "examples": [
    {"en": "Are you a student?", "cn": "你是学生吗？", "hl": ["Are"], "note": "be 提前"},
    {"en": "Can you swim?", "cn": "你会游泳吗？", "hl": ["Can"], "note": "情态动词提前"},
    {"en": "Why are you late?", "cn": "你为什么迟到？", "hl": ["Why"], "note": "疑问词 why 开头"}
   ]},
  {"t": "祈使句 & 感叹句套路", "rule": "祈使=动词原形开头，否定用 Don't；感叹：What + 名词短语 / How + 形容词/副词。",
   "examples": [
    {"en": "Don't worry.", "cn": "别担心。", "hl": ["Don't"], "note": "祈使句否定"},
    {"en": "What a beautiful girl she is!", "cn": "她是个多漂亮的女孩啊！", "hl": ["What a beautiful girl"], "note": "What + 名词短语"},
    {"en": "How beautiful the girl is!", "cn": "这女孩多漂亮啊！", "hl": ["How beautiful"], "note": "How + 形容词"}
   ]}
 ],
 "pitfalls": ["感叹句别搞混：What + 名词短语；How + 形容词/副词。", "祈使句的主语 you 通常省略：Come here. 而不是 You come here."],
 "mistakes": [
  {"wrong": "What beautiful the girl is!", "right": "How beautiful the girl is!", "why": "beautiful 是形容词，感叹句用 How 开头。"},
  {"wrong": "Why you are late?", "right": "Why are you late?", "why": "疑问句主谓要倒装。"}
 ],
 "selfcheck": [
  {"q": "What a clever boy! 和 How clever the boy is! 意思相同吗？", "a": "相同", "why": "都是“多聪明的男孩”，只是结构不同。"},
  {"q": "Open the door. 属于哪种句子？", "a": "祈使句", "why": "动词原形开头表命令/请求。"}
 ],
 "source": "浙江专升本考纲·第一章 + VocaFlash ADHD 结构化重写"},{
 "id": 3, "title": "名词：可数不可数、复数与所有格", "category": "词法·名词",
 "level": "入门", "est_minutes": 7, "tags": ["可数名词", "不可数", "所有格"], "cefr": "A2",
 "formula": "可数：a/an + 单数，复数加 s · 不可数：不加 s，用 a piece of 量化 · 所有格：有生命 's，无生命 of",
 "sections": [
  {"t": "可数 vs 不可数", "rule": "可数名词有单复数；不可数名词永远单数形式，不能用 a/an。",
   "examples": [
    {"en": "I have two apples.", "cn": "我有两个苹果。", "hl": ["two apples"], "note": "可数，two + 复数"},
    {"en": "I need some water.", "cn": "我需要一些水。", "hl": ["water"], "note": "water 不可数，不加 s"}
   ]},
  {"t": "复数变化规则", "rule": "一般 +s；辅音+y 变 ies；s/x/ch/sh 结尾 +es；f/fe 变 ves。",
   "examples": [
    {"en": "book → books", "cn": "书", "hl": ["books"], "note": "一般加 s"},
    {"en": "city → cities", "cn": "城市", "hl": ["cities"], "note": "辅音+y 变 ies"},
    {"en": "box → boxes", "cn": "盒子", "hl": ["boxes"], "note": "x 结尾加 es"},
    {"en": "knife → knives", "cn": "小刀", "hl": ["knives"], "note": "fe 变 ves"}
   ]},
  {"t": "不规则复数（死记高频）", "rule": "man→men, woman→women, child→children, foot→feet, tooth→teeth, mouse→mice。",
   "examples": [
    {"en": "child → children", "cn": "孩子", "hl": ["children"], "note": "不规则"},
    {"en": "foot → feet", "cn": "脚", "hl": ["feet"], "note": "不规则"}
   ]},
  {"t": "高频不可数名词 + 量词", "rule": "advice, information, news, furniture, homework, money 等不加 s；要数用 a piece of。",
   "examples": [
    {"en": "I need some advice.", "cn": "我需要一些建议。", "hl": ["some advice"], "note": "advice 不可数"},
    {"en": "The news is good.", "cn": "这个消息是好的。", "hl": ["news", "is"], "note": "news 不可数，谓语用 is"},
    {"en": "two bottles of milk", "cn": "两瓶牛奶", "hl": ["two bottles of milk"], "note": "不可数 + 量词量化"}
   ]},
  {"t": "所有格：'s 还是 of？", "rule": "有生命用 's；无生命用 of；s 结尾复数只加撇号。",
   "examples": [
    {"en": "Tom's bike", "cn": "汤姆的自行车", "hl": ["Tom's"], "note": "有生命 + 's"},
    {"en": "the door of the room", "cn": "房间的门", "hl": ["of the room"], "note": "无生命用 of"},
    {"en": "the students' books", "cn": "学生们的书", "hl": ["students'"], "note": "复数 s 后只加撇号"}
   ]}
 ],
 "pitfalls": ["money, water 不可数：a money 是错的，要说 some money。", "news 结尾是 s 但不可数：The news is good.（用 is 不用 are）"],
 "mistakes": [
  {"wrong": "an information", "right": "some information / a piece of information", "why": "information 不可数，不能用 a/an。"},
  {"wrong": "The news are good.", "right": "The news is good.", "why": "news 形式是复数但意义为单数。"}
 ],
 "selfcheck": [
  {"q": "a piece of paper 中 paper 是可数还是不可数？", "a": "不可数", "why": "用 a piece of 量化，说明不可数。"},
  {"q": "the teachers' office 是什么意思？", "a": "老师们的办公室", "why": "teachers 复数 + 撇号，表所有。"}
 ],
 "source": "浙江专升本考纲·名词 + VocaFlash ADHD 结构化重写"},
{
 "id": 4, "title": "代词：人称、物主、反身与不定代词", "category": "词法·代词",
 "level": "入门", "est_minutes": 7, "tags": ["代词", "物主代词", "反身代词"], "cefr": "A2",
 "formula": "主格做主语(he) · 宾格做宾语(him) · 形物代+名词(his book) · 名物代独立(his) · 反身-self( himself)",
 "sections": [
  {"t": "人称代词：主格 vs 宾格", "rule": "主格放动词前做主语；宾格放动词/介词后做宾语。",
   "examples": [
    {"en": "He likes her.", "cn": "他喜欢她。", "hl": ["He", "her"], "note": "He 主语(主格)，her 宾语(宾格)"},
    {"en": "Give it to me.", "cn": "把它给我。", "hl": ["me"], "note": "介词 to 后用宾格 me"}
   ]},
  {"t": "物主代词：形物代 vs 名物代", "rule": "形物代后面必须跟名词(my book)；名物代独立使用，后面不跟名词(mine)。",
   "examples": [
    {"en": "This is my book.", "cn": "这是我的书。", "hl": ["my"], "note": "形物代 my + 名词 book"},
    {"en": "This book is mine.", "cn": "这本书是我的。", "hl": ["mine"], "note": "名物代 mine 独立"}
   ]},
  {"t": "反身代词：-self/-selves", "rule": "主语和宾语是同一个人时用反身代词；常见固定搭配 by oneself。",
   "examples": [
    {"en": "He taught himself English.", "cn": "他自学英语。", "hl": ["himself"], "note": "主语 he = 宾语 himself"},
    {"en": "She did it by herself.", "cn": "她独自完成的。", "hl": ["by herself"], "note": "by oneself = 独自"}
   ]},
  {"t": "不定代词：some/any, every, no + thing/body/one", "rule": "some 用于肯定，any 用于否定/疑问；复合不定代词后面谓语用单数。",
   "examples": [
    {"en": "I have something to say.", "cn": "我有话要说。", "hl": ["something"], "note": "肯定句用 some 系列"},
    {"en": "Is there anything in the box?", "cn": "盒子里有什么吗？", "hl": ["anything"], "note": "疑问句用 any 系列"},
    {"en": "Everyone is here.", "cn": "大家都到了。", "hl": ["Everyone", "is"], "note": "复合不定代词作主语，谓语用单数 is"}
   ]}
 ],
 "pitfalls": ["形物代和名物代别混：This is my book. ≠ This book is my.（错），应说 This book is mine.", "everyone 后面动词用单数：Everyone is here.（不用 are）"],
 "mistakes": [
  {"wrong": "This book is my.", "right": "This book is mine.", "why": "be 后面要名物代 mine，形物代 my 不能单独用。"},
  {"wrong": "Everyone are here.", "right": "Everyone is here.", "why": "everyone 视为单数。"}
 ],
 "selfcheck": [
  {"q": "She bought a gift for ____. (her / herself)", "a": "herself", "why": "买给自己，宾语=主语，用反身代词。"},
  {"q": "This is ____ book. (my / mine)", "a": "my", "why": "后面有名词 book，用形物代。"}
 ],
 "source": "浙江专升本考纲·代词 + VocaFlash ADHD 结构化重写"},
{
 "id": 5, "title": "形容词与副词：比较级、最高级与易混点", "category": "词法·形副",
 "level": "进阶", "est_minutes": 8, "tags": ["比较级", "最高级", "形容词副词"], "cefr": "B1",
 "formula": "比较级：A + 比较级 + than B · 最高级：the + 最高级 + of/in · 多音节用 more/most",
 "sections": [
  {"t": "比较级：两个人/物比", "rule": "短词 +er than；多音节 more + 原级 than。",
   "examples": [
    {"en": "Tom is taller than Jack.", "cn": "汤姆比杰克高。", "hl": ["taller than"], "note": "tall 短词 +er"},
    {"en": "This book is more interesting than that one.", "cn": "这本书比那本更有趣。", "hl": ["more interesting than"], "note": "interesting 多音节用 more"}
   ]},
  {"t": "最高级：三者以上比", "rule": "the + 最高级 + in/of + 范围。",
   "examples": [
    {"en": "She is the tallest in our class.", "cn": "她是我们班最高的。", "hl": ["the tallest in"], "note": "in + 群体"},
    {"en": "It is the most beautiful city of all.", "cn": "它是所有城市中最美的。", "hl": ["the most beautiful"], "note": "多音节用 the most"}
   ]},
  {"t": "不规则变化（死记）", "rule": "good/well→better→best；bad/badly→worse→worst；many/much→more→most；little→less→least。",
   "examples": [
    {"en": "His English is better than mine.", "cn": "他的英语比我的好。", "hl": ["better"], "note": "good 的不规则比较级"},
    {"en": "This is the worst day ever.", "cn": "这是最糟糕的一天。", "hl": ["worst"], "note": "bad 的不规则最高级"}
   ]},
  {"t": "形容词 vs 副词 & 易混词", "rule": "修饰名词用形容词，修饰动词/句子用副词；good 是形容词，well 是副词。",
   "examples": [
    {"en": "He is a good student.", "cn": "他是个好学生。", "hl": ["good"], "note": "good 修饰名词 student"},
    {"en": "He speaks English well.", "cn": "他英语说得很好。", "hl": ["well"], "note": "well 修饰动词 speaks"}
   ]}
 ],
 "pitfalls": ["more 和 -er 不能同时用：more taller 是错的。", "最高级前面一般要 the：She is tallest. 应为 She is the tallest."],
 "mistakes": [
  {"wrong": "He is more taller than me.", "right": "He is taller than me.", "why": "more 和 -er 不能叠用。"},
  {"wrong": "She sings good.", "right": "She sings well.", "why": "修饰动词 sing 用副词 well。"}
 ],
 "selfcheck": [
  {"q": "This is ____ (interesting) book of the three.", "a": "the most interesting", "why": "三者以上用 the most + 多音节形容词。"},
  {"q": "My bag is heavier ____ yours. (than / then)", "a": "than", "why": "比较级用 than。"}
 ],
 "source": "浙江专升本考纲·形副 + VocaFlash ADHD 结构化重写"},
{
 "id": 6, "title": "冠词与数词：a/an/the 与数字表达", "category": "词法·冠数",
 "level": "入门", "est_minutes": 6, "tags": ["冠词", "a an the", "数词"], "cefr": "A2",
 "formula": "a/an 表泛指(一) · the 表特指(那个) · 复数/不可数泛指不加冠词",
 "sections": [
  {"t": "a vs an：看发音不看字母", "rule": "元音音素开头用 an（an hour 但 a university）。",
   "examples": [
    {"en": "a book", "cn": "一本书", "hl": ["a"], "note": "辅音音素开头用 a"},
    {"en": "an apple", "cn": "一个苹果", "hl": ["an"], "note": "元音音素开头用 an"},
    {"en": "an hour", "cn": "一小时", "hl": ["an hour"], "note": "h 不发音，hour 以元音开头"},
    {"en": "a university", "cn": "一所大学", "hl": ["a university"], "note": "u 发 /ju/ 辅音开头，用 a"}
   ]},
  {"t": "the：特指双方都知道的", "rule": "再次提到、独一无二、乐器、最高级前用 the。",
   "examples": [
    {"en": "I saw a dog. The dog was black.", "cn": "我看到一只狗。那只狗是黑的。", "hl": ["a dog", "The dog"], "note": "第一次 a，再次提到 the"},
    {"en": "the sun", "cn": "太阳", "hl": ["the sun"], "note": "独一无二"},
    {"en": "She plays the piano.", "cn": "她弹钢琴。", "hl": ["the piano"], "note": "乐器前用 the"}
   ]},
  {"t": "零冠词：什么时候不加", "rule": "复数泛指、不可数泛指、三餐、球类、by+交通工具前不加。",
   "examples": [
    {"en": "I like apples.", "cn": "我喜欢苹果。", "hl": ["apples"], "note": "复数泛指不加 the"},
    {"en": "We have breakfast at 7.", "cn": "我们 7 点吃早饭。", "hl": ["breakfast"], "note": "三餐前不加"},
    {"en": "He goes to school by bus.", "cn": "他坐公交车上学。", "hl": ["by bus"], "note": "by+交通工具不加冠词"}
   ]},
  {"t": "数词：基数词与序数词", "rule": "基数词表数量(one, two)；序数词表顺序(first, second)，一般加 the。",
   "examples": [
    {"en": "There are three books.", "cn": "有三本书。", "hl": ["three"], "note": "基数词表数量"},
    {"en": "He is the first to come.", "cn": "他是第一个到的。", "hl": ["the first"], "note": "序数词前加 the"}
   ]}
 ],
 "pitfalls": ["a 还是 an 看发音：an hour / a university / an honest man。", "特指才用 the：I like apples.（泛指，不加 the）"],
 "mistakes": [
  {"wrong": "a hour", "right": "an hour", "why": "hour 的 h 不发音，以元音开头。"},
  {"wrong": "She plays piano.", "right": "She plays the piano.", "why": "乐器名词前要 the。"}
 ],
 "selfcheck": [
  {"q": "an umbrella 还是 a umbrella？", "a": "an umbrella", "why": "umbrella 以元音音素开头。"},
  {"q": "I like ____ (the / 不填) music.", "a": "不填", "why": "music 不可数泛指，不加冠词。"}
 ],
 "source": "浙江专升本考纲·冠数 + VocaFlash ADHD 结构化重写"},
{
 "id": 7, "title": "介词与连词：高频搭配一网打尽", "category": "词法·介连",
 "level": "进阶", "est_minutes": 8, "tags": ["介词", "连词", "固定搭配"], "cefr": "B1",
 "formula": "时间：at+钟点 / on+天 / in+月年 · 地点：at+点 / in+范围 · 连词：and/but/or/so",
 "sections": [
  {"t": "时间介词：at/on/in", "rule": "at+时刻；on+具体某天；in+月/年/季节/早晚。",
   "examples": [
    {"en": "The meeting is at 9:00.", "cn": "会议在 9 点。", "hl": ["at 9:00"], "note": "at+钟点"},
    {"en": "We meet on Monday.", "cn": "我们周一见面。", "hl": ["on Monday"], "note": "on+具体某天"},
    {"en": "I was born in 2003.", "cn": "我出生于 2003 年。", "hl": ["in 2003"], "note": "in+年份"},
    {"en": "in the morning", "cn": "在早上", "hl": ["in the morning"], "note": "in+时间段"}
   ]},
  {"t": "地点介词：at/in/on", "rule": "at+小地点(车站)；in+大范围(城市)；on+表面(桌上)。",
   "examples": [
    {"en": "Wait for me at the station.", "cn": "在车站等我。", "hl": ["at the station"], "note": "at+具体地点"},
    {"en": "She lives in Shanghai.", "cn": "她住在上海。", "hl": ["in Shanghai"], "note": "in+城市"},
    {"en": "The book is on the desk.", "cn": "书在桌子上。", "hl": ["on the desk"], "note": "on+表面"}
   ]},
  {"t": "高频介词搭配（固定死记）", "rule": "be good at, be interested in, look forward to, depend on, listen to。",
   "examples": [
    {"en": "She is good at math.", "cn": "她擅长数学。", "hl": ["good at"], "note": "be good at"},
    {"en": "I look forward to seeing you.", "cn": "我期待见到你。", "hl": ["look forward to"], "note": "to 后接 doing"},
    {"en": "It depends on the weather.", "cn": "这取决于天气。", "hl": ["depends on"], "note": "depend on"}
   ]},
  {"t": "并列连词：and/but/or/so", "rule": "and 递进；but 转折；or 选择/否则；so 结果。",
   "examples": [
    {"en": "I like tea and coffee.", "cn": "我喜欢茶和咖啡。", "hl": ["and"], "note": "并列"},
    {"en": "He is poor but honest.", "cn": "他穷但诚实。", "hl": ["but"], "note": "转折"},
    {"en": "Hurry up, or you'll be late.", "cn": "快点，否则你会迟到。", "hl": ["or"], "note": "否则"},
    {"en": "It was late, so I went home.", "cn": "天晚了，所以我回家了。", "hl": ["so"], "note": "结果"}
   ]}
 ],
 "pitfalls": ["look forward to 后接 doing 不是 do：look forward to seeing you。", "in the morning 但 on Monday morning：具体某天的早晚用 on。"],
 "mistakes": [
  {"wrong": "I look forward to hear from you.", "right": "I look forward to hearing from you.", "why": "to 是介词，后接 doing。"},
  {"wrong": "She is interested at music.", "right": "She is interested in music.", "why": "固定搭配 be interested in。"}
 ],
 "selfcheck": [
  {"q": "I will see you ____ Friday. (at / on / in)", "a": "on", "why": "具体某天用 on。"},
  {"q": "The bus arrived ____ 8 o'clock. (at / in)", "a": "at", "why": "at+钟点。"}
 ],
 "source": "浙江专升本考纲·介连 + VocaFlash ADHD 结构化重写"},
{
 "id": 8, "title": "动词分类与五大基本句型", "category": "动词·分类",
 "level": "进阶", "est_minutes": 7, "tags": ["动词", "及物动词", "基本句型"], "cefr": "B1",
 "formula": "五句型：S+V / S+V+O / S+V+P / S+V+O+O / S+V+O+C",
 "sections": [
  {"t": "动词分类：实义/连系/助/情态", "rule": "实义动词有完整意义；连系动词 be/feel/become 后接表语；助动词帮忙构成时态疑问；情态动词表能力可能。",
   "examples": [
    {"en": "She sings well.", "cn": "她唱得好。", "hl": ["sings"], "note": "实义动词"},
    {"en": "He became a doctor.", "cn": "他成了医生。", "hl": ["became"], "note": "连系动词+表语"},
    {"en": "I can swim.", "cn": "我会游泳。", "hl": ["can"], "note": "情态动词"}
   ]},
  {"t": "五种基本句型（万能骨架）", "rule": "S+V（主谓）；S+V+O（主谓宾）；S+V+P（主系表）；S+V+O+O（双宾）；S+V+O+C（宾补）。",
   "examples": [
    {"en": "The sun rises.", "cn": "太阳升起。", "hl": [], "note": "S+V 不及物"},
    {"en": "I love music.", "cn": "我爱音乐。", "hl": ["love music"], "note": "S+V+O"},
    {"en": "She is a teacher.", "cn": "她是老师。", "hl": ["is a teacher"], "note": "S+V+P 主系表"},
    {"en": "He gave me a book.", "cn": "他给了我一本书。", "hl": ["gave me a book"], "note": "S+V+O+O 双宾"},
    {"en": "We made him captain.", "cn": "我们选他当队长。", "hl": ["made him captain"], "note": "S+V+O+C 宾补"}
   ]},
  {"t": "及物 vs 不及物", "rule": "及物动词后直接跟宾语；不及物动词要加介词才能跟宾语。",
   "examples": [
    {"en": "I like music.", "cn": "我喜欢音乐。", "hl": ["like music"], "note": "like 及物，直接跟宾语"},
    {"en": "She listens to music.", "cn": "她听音乐。", "hl": ["listens to"], "note": "listen 不及物，加 to"}
   ]}
 ],
 "pitfalls": ["系动词后跟形容词不是副词：She looks happy.（不是 happily）", "双宾句两个宾语可互换位置但要加 to/for：give me a book = give a book to me。"],
 "mistakes": [
  {"wrong": "She looks happily.", "right": "She looks happy.", "why": "looks 是系动词，后接形容词表状态。"},
  {"wrong": "He gave to me a book.", "right": "He gave me a book.", "why": "双宾 give sb sth，不加 to。"}
 ],
 "selfcheck": [
  {"q": "She became a teacher. 属于哪种句型？", "a": "S+V+P 主系表", "why": "became 系动词 + 表语。"},
  {"q": "listen 是及物还是不及物动词？", "a": "不及物", "why": "要加介词 to 才能跟宾语。"}
 ],
 "source": "浙江专升本考纲·动词 + VocaFlash ADHD 结构化重写"},
{
 "id": 9, "title": "时态（上）：一般时与进行时", "category": "动词·时态",
 "level": "进阶", "est_minutes": 8, "tags": ["一般现在时", "进行时", "时态"], "cefr": "B1",
 "formula": "一般现在 do/does(常态) · 一般过去 did(过去) · 现在进行 am/is/are+doing(此刻) · 过去进行 was/were+doing(过去某刻)",
 "sections": [
  {"t": "一般现在时：说“常态”", "rule": "主语+动词原形（三单加 s/es）。用于习惯、事实、时刻表。",
   "examples": [
    {"en": "I drink coffee every morning.", "cn": "我每天早上喝咖啡。", "hl": ["drink"], "note": "every morning = 常态信号词"},
    {"en": "She works in a hospital.", "cn": "她在医院工作。", "hl": ["works"], "note": "三单加 s"},
    {"en": "The train leaves at 8:00.", "cn": "火车 8 点发车。", "hl": ["leaves"], "note": "时刻表用一般现在"}
   ]},
  {"t": "一般过去时：说“过去的事”", "rule": "动词用过去式（规则 +ed）。用于明确的过去时间。",
   "examples": [
    {"en": "I visited Beijing last year.", "cn": "我去年去了北京。", "hl": ["visited"], "note": "last year = 过去信号词"},
    {"en": "She went home yesterday.", "cn": "她昨天回家了。", "hl": ["went"], "note": "go 的不规则过去式"}
   ]},
  {"t": "现在进行时：此刻正在做", "rule": "am/is/are + doing。用于此刻动作或临时安排。",
   "examples": [
    {"en": "I am reading a book now.", "cn": "我正在读书。", "hl": ["am reading"], "note": "now = 进行时信号词"},
    {"en": "She is cooking dinner.", "cn": "她在做晚饭。", "hl": ["is cooking"], "note": "is + doing"}
   ]},
  {"t": "过去进行时：过去某刻在做", "rule": "was/were + doing，常与 when/while 连用。",
   "examples": [
    {"en": "I was watching TV when he came.", "cn": "他进来时我正在看电视。", "hl": ["was watching"], "note": "was + doing"},
    {"en": "They were playing while I studied.", "cn": "我学习时他们在玩。", "hl": ["were playing"], "note": "while 引导的背景动作"}
   ]}
 ],
 "pitfalls": ["一般现在时三单要加 s：He like music 是错的，应 He likes music。", "进行时动词不能是静态动词：I am knowing 是错的，应 I know。"],
 "mistakes": [
  {"wrong": "He like music.", "right": "He likes music.", "why": "三单主语 he，动词加 s。"},
  {"wrong": "I am knowing the answer.", "right": "I know the answer.", "why": "know 是静态动词，不用进行时。"}
 ],
 "selfcheck": [
  {"q": "Look! It ____ (rain) now.", "a": "is raining", "why": "now 提示用现在进行时。"},
  {"q": "She ____ (go) to school by bus every day.", "a": "goes", "why": "every day 提示一般现在，三单加 es。"}
 ],
 "source": "浙江专升本考纲·时态 + VocaFlash ADHD 结构化重写"},
{
 "id": 10, "title": "时态（下）：完成时、过去将来时", "category": "动词·时态",
 "level": "进阶", "est_minutes": 9, "tags": ["现在完成时", "过去完成时", "时态"], "cefr": "B1",
 "formula": "现在完成 have/has + 过去分词(对现在有影响) · 过去完成 had + 过去分词(过去的过去) · 过去将来 would + 原形",
 "sections": [
  {"t": "现在完成时：过去发生、影响现在", "rule": "have/has + 过去分词。信号词：already, yet, just, ever, never, since, for。",
   "examples": [
    {"en": "I have finished my homework.", "cn": "我已经做完作业了。", "hl": ["have finished"], "note": "结果影响现在"},
    {"en": "She has lived here for 5 years.", "cn": "她住这里 5 年了。", "hl": ["has lived", "for 5 years"], "note": "for+时间段"},
    {"en": "Have you ever been to Beijing?", "cn": "你去过北京吗？", "hl": ["Have you ever been"], "note": "ever 表经验"}
   ]},
  {"t": "过去完成时：过去的过去", "rule": "had + 过去分词。常与 by the time / before 连用。",
   "examples": [
    {"en": "By the time I arrived, the train had left.", "cn": "我到的时候火车已经开了。", "hl": ["had left"], "note": "过去的过去"},
    {"en": "She said she had seen the movie.", "cn": "她说她看过那部电影。", "hl": ["had seen"], "note": "said 之前看过"}
   ]},
  {"t": "过去将来时：从过去看未来", "rule": "would + 动词原形；was/were going to + 原形。",
   "examples": [
    {"en": "He said he would come the next day.", "cn": "他说他第二天会来。", "hl": ["would come"], "note": "从 said 的视角看未来"},
    {"en": "I was going to call you.", "cn": "我本来要给你打电话。", "hl": ["was going to call"], "note": "过去打算"}
   ]}
 ],
 "pitfalls": ["for+时间段，since+时间点：for 5 years / since 2020。", "短暂动词(come, go, die)不能与 for 长时间连用：He has come for 2 hours 是错的。"],
 "mistakes": [
  {"wrong": "I have lived here since 5 years.", "right": "I have lived here for 5 years.", "why": "since 后接时间点，for 后接时间段。"},
  {"wrong": "He has gone to Beijing twice.", "right": "He has been to Beijing twice.", "why": "gone 表示去了没回，been 表示去过。"}
 ],
 "selfcheck": [
  {"q": "I ____ (live) here since 2020.", "a": "have lived", "why": "since 时间点 + 现在完成。"},
  {"q": "She ____ (finish) her work before I came.", "a": "had finished", "why": "came 之前完成 = 过去的过去。"}
 ],
 "source": "浙江专升本考纲·时态 + VocaFlash ADHD 结构化重写"},
{
 "id": 11, "title": "被动语态：be + 过去分词", "category": "动词·语态",
 "level": "进阶", "est_minutes": 8, "tags": ["被动语态", "be+done", "语态"], "cefr": "B1",
 "formula": "被动 = 主语 + be(随时态变) + 过去分词 · 动作执行者用 by",
 "sections": [
  {"t": "什么时候用被动", "rule": "不知道/不重要/想强调动作承受者时用被动。",
   "examples": [
    {"en": "My bike was stolen.", "cn": "我的自行车被偷了。", "hl": ["was stolen"], "note": "不知道谁偷的"},
    {"en": "English is spoken all over the world.", "cn": "全世界都说英语。", "hl": ["is spoken"], "note": "强调英语被说"}
   ]},
  {"t": "各时态的被动公式", "rule": "一般现在 is/am/are + done；一般过去 was/were + done；现在完成 has/have been + done；情态 can/must be + done。",
   "examples": [
    {"en": "The room is cleaned every day.", "cn": "房间每天被打扫。", "hl": ["is cleaned"], "note": "一般现在被动"},
    {"en": "The bridge was built in 2000.", "cn": "这座桥建于 2000 年。", "hl": ["was built"], "note": "一般过去被动"},
    {"en": "The work has been finished.", "cn": "工作已经完成。", "hl": ["has been finished"], "note": "现在完成被动"},
    {"en": "The rules must be followed.", "cn": "规则必须遵守。", "hl": ["must be followed"], "note": "情态动词被动"}
   ]},
  {"t": "带 by 的被动 & 主动转被动", "rule": "动作执行者用 by 引出；主动的宾语变被动的主语。",
   "examples": [
    {"en": "The cake was made by my mother.", "cn": "蛋糕是我妈妈做的。", "hl": ["was made by my mother"], "note": "by + 执行者"},
    {"en": "She wrote the letter. → The letter was written by her.", "cn": "她写了这封信 → 信是她写的。", "hl": ["was written"], "note": "主动宾语变被动主语"}
   ]}
 ],
 "pitfalls": ["被动语态中过去分词不变：was wrote 是错的，应 was written。", "get + done 也表被动（口语）：He got hurt. 他受伤了。"],
 "mistakes": [
  {"wrong": "The window was broke.", "right": "The window was broken.", "why": "被动要用过去分词 broken。"},
  {"wrong": "This book was wrote by him.", "right": "This book was written by him.", "why": "write 的过去分词是 written。"}
 ],
 "selfcheck": [
  {"q": "A new school ____ (build) here last year.", "a": "was built", "why": "last year 过去 + 被动。"},
  {"q": "The homework must ____ (finish) today.", "a": "be finished", "why": "情态动词 + be + 过去分词。"}
 ],
 "source": "浙江专升本考纲·语态 + VocaFlash ADHD 结构化重写"},
{
 "id": 12, "title": "非谓语动词：to do / doing / done 三兄弟", "category": "动词·非谓语",
 "level": "进阶", "est_minutes": 9, "tags": ["不定式", "动名词", "过去分词"], "cefr": "B1",
 "formula": "to do(目的/将来) · doing(习惯/进行/主动) · done(被动/完成) — 一句话只能有一个谓语",
 "sections": [
  {"t": "一句话只有一个谓语", "rule": "句子里只能有一个真正谓语，其余动词要变成 to do / doing / done。",
   "examples": [
    {"en": "I want to learn English.", "cn": "我想学英语。", "hl": ["to learn"], "note": "want + to do"},
    {"en": "She enjoys reading books.", "cn": "她喜欢读书。", "hl": ["reading"], "note": "enjoy + doing"}
   ]},
  {"t": "to do：表目的/将来", "rule": "want, decide, hope, plan, try + to do；表目的用 to do。",
   "examples": [
    {"en": "I decided to study abroad.", "cn": "我决定出国留学。", "hl": ["to study"], "note": "decide + to do"},
    {"en": "He came here to help us.", "cn": "他来这里是来帮我们的。", "hl": ["to help"], "note": "表目的"}
   ]},
  {"t": "doing：习惯/进行/主动", "rule": "enjoy, finish, mind, practice + doing；介词后也接 doing。",
   "examples": [
    {"en": "She finished doing her homework.", "cn": "她做完作业了。", "hl": ["doing"], "note": "finish + doing"},
    {"en": "He is good at playing basketball.", "cn": "他擅长打篮球。", "hl": ["playing"], "note": "介词 at 后接 doing"}
   ]},
  {"t": "done：被动/完成", "rule": "过去分词表被动或完成，常做定语或状语。",
   "examples": [
    {"en": "The broken window was fixed.", "cn": "那扇破窗户修好了。", "hl": ["broken"], "note": "broken 表被动，修饰 window"},
    {"en": "Given more time, I can do better.", "cn": "给我更多时间，我能做得更好。", "hl": ["Given"], "note": "过去分词作状语"}
   ]}
 ],
 "pitfalls": ["有些动词后只能接 doing：enjoy, finish, mind, practice, avoid。", "look forward to 的 to 是介词：to doing 不是 to do。"],
 "mistakes": [
  {"wrong": "I enjoy to play basketball.", "right": "I enjoy playing basketball.", "why": "enjoy 后接 doing。"},
  {"wrong": "He wants going home.", "right": "He wants to go home.", "why": "want 后接 to do。"}
 ],
 "selfcheck": [
  {"q": "She practices ____ (speak) English every day.", "a": "speaking", "why": "practice 后接 doing。"},
  {"q": "I hope ____ (see) you soon.", "a": "to see", "why": "hope 后接 to do。"}
 ],
 "source": "浙江专升本考纲·非谓语 + VocaFlash ADHD 结构化重写"},
{
 "id": 13, "title": "主谓一致：谓语跟着主语走", "category": "动词·主谓一致",
 "level": "进阶", "est_minutes": 7, "tags": ["主谓一致", "就近原则", "with"], "cefr": "B1",
 "formula": "谓语跟真正的主语走 · 就近原则：there be / either...or 看最近的名词",
 "sections": [
  {"t": "基本规则：单数主语配单数谓语", "rule": "主语是单数/不可数，谓语用单数；复数主语用复数谓语。",
   "examples": [
    {"en": "He is my friend.", "cn": "他是我的朋友。", "hl": ["He is"], "note": "单数主语配 is"},
    {"en": "They are my friends.", "cn": "他们是我的朋友。", "hl": ["They are"], "note": "复数主语配 are"},
    {"en": "The news is good.", "cn": "消息是好的。", "hl": ["news is"], "note": "news 不可数，用 is"}
   ]},
  {"t": "with/together with 不算主语", "rule": "A with B 的谓语跟 A 走：主语仍是 A。",
   "examples": [
    {"en": "The teacher with his students is here.", "cn": "老师和学生们在这里。", "hl": ["teacher with his students", "is"], "note": "谓语跟 teacher，用 is"}
   ]},
  {"t": "就近原则", "rule": "there be, either...or, neither...nor, not only...but also 中谓语跟最近的名词。",
   "examples": [
    {"en": "There is a pen and two books on the desk.", "cn": "桌上有一支笔和两本书。", "hl": ["There is", "a pen"], "note": "就近 a pen，用 is"},
    {"en": "Either you or he is wrong.", "cn": "要么你错，要么他错。", "hl": ["he is"], "note": "就近 he，用 is"}
   ]},
  {"t": "each/every 主语用单数", "rule": "each, every, either, neither 作主语用单数谓语。",
   "examples": [
    {"en": "Each student has a book.", "cn": "每个学生都有一本书。", "hl": ["Each student has"], "note": "each 用单数 has"},
    {"en": "Every day is a new chance.", "cn": "每天都是新机会。", "hl": ["Every day is"], "note": "every 用单数 is"}
   ]}
 ],
 "pitfalls": ["主语后跟 with/as well as/together with，谓语不受这些词影响。", "a number of 用复数，the number of 用单数：A number of students are... / The number of students is..."],
 "mistakes": [
  {"wrong": "The number of students are increasing.", "right": "The number of students is increasing.", "why": "the number of 是主语，用单数。"},
  {"wrong": "Each of the boys have a ball.", "right": "Each of the boys has a ball.", "why": "each 作主语用单数。"}
 ],
 "selfcheck": [
  {"q": "There ____ (be) a book and two pens on the desk.", "a": "is", "why": "就近原则，最近的是 a book。"},
  {"q": "The teacher with his students ____ (be) in the room.", "a": "is", "why": "谓语跟 teacher。"}
 ],
 "source": "浙江专升本考纲·主谓一致 + VocaFlash ADHD 结构化重写"},
{
 "id": 14, "title": "定语从句：who/which/that 怎么选", "category": "从句·定语",
 "level": "进阶", "est_minutes": 9, "tags": ["定语从句", "关系代词", "who which that"], "cefr": "B1",
 "formula": "先行词是人 → who/that · 是物 → which/that · 关系词在从句中做成分",
 "sections": [
  {"t": "什么是定语从句", "rule": "一个句子跟在名词后，修饰这个名词（先行词）。关系代词连接两句话。",
   "examples": [
    {"en": "The boy who is standing there is my brother.", "cn": "站在那里的男孩是我哥哥。", "hl": ["who"], "note": "boy 是人，用 who"},
    {"en": "The book which I bought is interesting.", "cn": "我买的书很有趣。", "hl": ["which"], "note": "book 是物，用 which"}
   ]},
  {"t": "who/which/that 的选择", "rule": "人用 who/that；物用 which/that；人和物混合只能用 that。",
   "examples": [
    {"en": "The man who helped me is a doctor.", "cn": "帮助我的那个人是医生。", "hl": ["who"], "note": "man 是人"},
    {"en": "The dog that I saw was black.", "cn": "我看到的那只狗是黑的。", "hl": ["that"], "note": "dog 是物，that 可替代 which"},
    {"en": "I know the man and his dog that are in the park.", "cn": "我认识公园里的那个男人和他的狗。", "hl": ["that"], "note": "人+物只能用 that"}
   ]},
  {"t": "关系代词做宾语可省略", "rule": "关系代词在从句中做宾语时，可以省略。",
   "examples": [
    {"en": "The book (that) I read is great.", "cn": "我读的那本书很棒。", "hl": ["(that) I read"], "note": "that 做 read 的宾语，可省"},
    {"en": "The girl (who) he loves is kind.", "cn": "他爱的那个女孩很善良。", "hl": ["(who) he loves"], "note": "who 做 loves 的宾语，可省"}
   ]},
  {"t": "whose = 谁的（表所属）", "rule": "whose 表示“先行词的…”，后面接名词。",
   "examples": [
    {"en": "The boy whose father is a teacher works hard.", "cn": "父亲是老师的那个男孩学习很努力。", "hl": ["whose father"], "note": "father 属于 the boy"}
   ]}
 ],
 "pitfalls": ["介词在关系代词前只能用 which/whom，不能用 who/that：the man with whom I talked（正式）。", "先行词被 the only/the very 修饰时只能用 that。"],
 "mistakes": [
  {"wrong": "The book which cover is red is mine.", "right": "The book whose cover is red is mine.", "why": "表示所属用 whose。"},
  {"wrong": "This is the best movie which I have seen.", "right": "This is the best movie that I have seen.", "why": "最高级后只用 that。"}
 ],
 "selfcheck": [
  {"q": "The girl ____ (who/which) is singing is my sister.", "a": "who", "why": "先行词是人。"},
  {"q": "I like the book ____ (which/who) you lent me.", "a": "which", "why": "先行词是物。"}
 ],
 "source": "浙江专升本考纲·定语从句 + VocaFlash ADHD 结构化重写"},
{
 "id": 15, "title": "名词性从句：主语/宾语/表语/同位语从句", "category": "从句·名词性",
 "level": "进阶", "est_minutes": 9, "tags": ["名词性从句", "宾语从句", "that"], "cefr": "B1",
 "formula": "从句当名词用：宾语从句 that/if/wh- 引导 · 语序永远是陈述语序",
 "sections": [
  {"t": "宾语从句：从句做宾语", "rule": "动词/介词后接从句。连接词：that(陈述)、if/whether(是否)、wh-词。语序必须陈述语序。",
   "examples": [
    {"en": "I know that he is right.", "cn": "我知道他是对的。", "hl": ["that he is right"], "note": "that 引导宾语从句"},
    {"en": "She asked if I liked music.", "cn": "她问我是否喜欢音乐。", "hl": ["if I liked music"], "note": "if 表是否"},
    {"en": "Do you know where he lives?", "cn": "你知道他住哪吗？", "hl": ["where he lives"], "note": "wh-词 + 陈述语序"}
   ]},
  {"t": "从句语序：永远陈述语序", "rule": "即使主句是疑问，从句也不倒装：Do you know where he lives? 不是 where does he live。",
   "examples": [
    {"en": "Can you tell me what time it is?", "cn": "你能告诉我现在几点吗？", "hl": ["what time it is"], "note": "陈述语序 it is，不是 is it"},
    {"en": "I don't know why he was late.", "cn": "我不知道他为什么迟到。", "hl": ["why he was late"], "note": "was late 不倒装"}
   ]},
  {"t": "主语从句：it 做形式主语", "rule": "that 从句做主语时常用 it 开头：It + is + adj + that从句。",
   "examples": [
    {"en": "It is important that we study hard.", "cn": "我们努力学习很重要。", "hl": ["It is important that"], "note": "it 形式主语，that 从句真正主语"},
    {"en": "That he passed the exam is true.", "cn": "他通过了考试是真的。", "hl": ["That he passed"], "note": "that 从句直接做主语"}
   ]},
  {"t": "表语从句 & 同位语从句", "rule": "表语从句在 be 后；同位语从句解释说明抽象名词(fact, idea, news)。",
   "examples": [
    {"en": "The reason is that he was ill.", "cn": "原因是他病了。", "hl": ["is that he was ill"], "note": "be 后接表语从句"},
    {"en": "The news that we won made us happy.", "cn": "我们赢了的消息让我们高兴。", "hl": ["that we won"], "note": "news 的同位语从句"}
   ]}
 ],
 "pitfalls": ["宾语从句连接词 that 在口语中常省略，但不能与 if 同时用。", "if/whether 都表“是否”，但介词后只能用 whether：It depends on whether...（不用 if）。"],
 "mistakes": [
  {"wrong": "Do you know where does he live?", "right": "Do you know where he lives?", "why": "从句用陈述语序，不倒装。"},
  {"wrong": "It depends on if he comes.", "right": "It depends on whether he comes.", "why": "介词后只能用 whether。"}
 ],
 "selfcheck": [
  {"q": "I don't know ____ he will come. (that / whether)", "a": "whether", "why": "表“是否”，用 whether。"},
  {"q": "____ (That/What) he said is true.", "a": "What", "why": "what 在从句中做宾语，表“他说的话”。"}
 ],
 "source": "浙江专升本考纲·名词性从句 + VocaFlash ADHD 结构化重写"},
{
 "id": 16, "title": "状语从句：时间/条件/原因/让步/结果", "category": "从句·状语",
 "level": "进阶", "est_minutes": 9, "tags": ["状语从句", "if", "when", "although"], "cefr": "B1",
 "formula": "连词开头 + 完整句子 = 状语从句：when/if/because/although/so...that",
 "sections": [
  {"t": "时间状语从句：when/while/as soon as", "rule": "when 表“当…时”；while 表“在…期间”；as soon as 表“一…就”。",
   "examples": [
    {"en": "When I got home, I called her.", "cn": "我到家时给她打了电话。", "hl": ["When I got home"], "note": "when + 从句"},
    {"en": "As soon as he arrives, we will start.", "cn": "他一到我们就开始。", "hl": ["As soon as he arrives"], "note": "主将从现"}
   ]},
  {"t": "条件状语从句：if/unless", "rule": "if 表“如果”；unless 表“除非(=if not)”。主将从现：主句将来时，从句用现在时。",
   "examples": [
    {"en": "If it rains tomorrow, we will stay home.", "cn": "如果明天下雨，我们就待在家。", "hl": ["If it rains", "will stay"], "note": "主将从现"},
    {"en": "You will fail unless you work hard.", "cn": "除非你努力，否则会失败。", "hl": ["unless you work"], "note": "unless = if not"}
   ]},
  {"t": "原因/让步/结果状语从句", "rule": "because 表原因；although/though 表让步（不能和 but 连用）；so...that 表结果。",
   "examples": [
    {"en": "He didn't come because he was ill.", "cn": "他没来因为他病了。", "hl": ["because he was ill"], "note": "原因"},
    {"en": "Although he is old, he works hard.", "cn": "虽然他老了，他工作很努力。", "hl": ["Although he is old"], "note": "让步，不与 but 连用"},
    {"en": "She is so kind that everyone likes her.", "cn": "她太善良了，每个人都喜欢她。", "hl": ["so kind that"], "note": "so...that 结果"}
   ]}
 ],
 "pitfalls": ["although 和 but 不能同时用：Although he is old, but he works hard 是错的。", "主将从现：if 从句用一般现在，不用 will。"],
 "mistakes": [
  {"wrong": "If it will rain, we will stay home.", "right": "If it rains, we will stay home.", "why": "if 从句用一般现在。"},
  {"wrong": "Although he is old, but he works hard.", "right": "Although he is old, he works hard.", "why": "although 与 but 二选一。"}
 ],
 "selfcheck": [
  {"q": "I will call you as soon as I ____ (get) home.", "a": "get", "why": "as soon as 从句用一般现在。"},
  {"q": "____ (Because/Although) it was raining, we went out.", "a": "Although", "why": "表让步：虽然下雨我们还是出去了。"}
 ],
 "source": "浙江专升本考纲·状语从句 + VocaFlash ADHD 结构化重写"},
{
 "id": 17, "title": "虚拟语气：与事实相反的“假设世界”", "category": "句式·虚拟",
 "level": "进阶", "est_minutes": 9, "tags": ["虚拟语气", "if", "would", "had"], "cefr": "B1",
 "formula": "与现在相反：if + 过去式, would + 原形 · 与过去相反：if + had done, would have done",
 "sections": [
  {"t": "什么是虚拟语气", "rule": "假设不真实的情况用虚拟：与现在/过去/将来事实相反。",
   "examples": [
    {"en": "If I were you, I would study harder.", "cn": "如果我是你，我会更努力学习。", "hl": ["If I were you", "would study"], "note": "与现在相反，were 固定"},
    {"en": "If I had time, I would travel.", "cn": "如果我有时间，我会去旅行。", "hl": ["If I had time", "would travel"], "note": "与现在相反：过去式+would"}
   ]},
  {"t": "与过去相反：if + had done, would have done", "rule": "对过去事实的假设，从句 had done，主句 would have done。",
   "examples": [
    {"en": "If I had studied hard, I would have passed.", "cn": "如果我努力学习，我就通过了。", "hl": ["had studied", "would have passed"], "note": "与过去相反"},
    {"en": "If he had come earlier, he would have seen her.", "cn": "如果他早点来，他就见到她了。", "hl": ["had come", "would have seen"], "note": "过去假设"}
   ]},
  {"t": "省略 if 的倒装", "rule": "把 had/were/should 提到主语前，省略 if。",
   "examples": [
    {"en": "Had I known, I would have helped.", "cn": "如果我早知道，我会帮忙的。", "hl": ["Had I known"], "note": "= If I had known"},
    {"en": "Were I you, I would accept.", "cn": "如果我是你，我会接受。", "hl": ["Were I you"], "note": "= If I were you"}
   ]},
  {"t": "wish 后的虚拟", "rule": "wish + 过去式（现在愿望）；wish + had done（过去遗憾）。",
   "examples": [
    {"en": "I wish I were taller.", "cn": "我希望我更高。", "hl": ["I wish I were"], "note": "现在愿望用 were"},
    {"en": "I wish I had studied harder.", "cn": "我多希望以前更努力学习。", "hl": ["had studied"], "note": "过去遗憾用 had done"}
   ]}
 ],
 "pitfalls": ["if 从句的 be 一律用 were：If I was you 是错的，应 If I were you。", "主将从现是一般现在，不是虚拟：If it rains（真实条件）。"],
 "mistakes": [
  {"wrong": "If I was you, I would go.", "right": "If I were you, I would go.", "why": "虚拟语气 be 用 were。"},
  {"wrong": "If I had time, I will travel.", "right": "If I had time, I would travel.", "why": "虚拟主句用 would。"}
 ],
 "selfcheck": [
  {"q": "If she ____ (be) here, she would help us.", "a": "were", "why": "与现在相反的虚拟，be 用 were。"},
  {"q": "I wish I ____ (go) to bed earlier last night.", "a": "had gone", "why": "对过去的遗憾用 had done。"}
 ],
 "source": "浙江专升本考纲·虚拟语气 + VocaFlash ADHD 结构化重写"},
{
 "id": 18, "title": "倒装句：把“不寻常”放句首", "category": "句式·倒装",
 "level": "进阶", "est_minutes": 8, "tags": ["倒装", "否定词", "only"], "cefr": "B1",
 "formula": "否定词/only+状语 放句首 → 助动词+主语(部分倒装) · Here/There 放句首 → 主谓直接换(完全倒装)",
 "sections": [
  {"t": "部分倒装：否定词开头", "rule": "never, seldom, hardly, little, not only, no sooner 等否定词放句首，助动词/be/情态提前。",
   "examples": [
    {"en": "Never have I seen such a movie.", "cn": "我从没看过这样的电影。", "hl": ["Never have I seen"], "note": "never 开头，have 提前"},
    {"en": "Little does he care about others.", "cn": "他很少关心别人。", "hl": ["Little does he care"], "note": "little 开头，does 提前"}
   ]},
  {"t": "only + 状语开头", "rule": "only + 状语/状语从句放句首，主句部分倒装；only 修饰主语不倒装。",
   "examples": [
    {"en": "Only in this way can we succeed.", "cn": "只有这样我们才能成功。", "hl": ["Only in this way can"], "note": "only+状语，can 提前"},
    {"en": "Only he knows the answer.", "cn": "只有他知道答案。", "hl": ["Only he"], "note": "only 修饰主语，不倒装"}
   ]},
  {"t": "完全倒装：Here/There/地点开头", "rule": "地点副词放句首，主语是名词时主谓直接调换。",
   "examples": [
    {"en": "Here comes the bus.", "cn": "公交车来了。", "hl": ["Here comes the bus"], "note": "完全倒装"},
    {"en": "Under the tree sat a boy.", "cn": "树下坐着一个男孩。", "hl": ["Under the tree sat"], "note": "地点状语开头"}
   ]},
  {"t": "so/neither 表“也一样”", "rule": "so + 助动词 + 主语（肯定）；neither/nor + 助动词 + 主语（否定）。",
   "examples": [
    {"en": "I like tea. So does he.", "cn": "我喜欢茶，他也喜欢。", "hl": ["So does he"], "note": "肯定也一样"},
    {"en": "He can't swim. Neither can I.", "cn": "他不会游泳，我也不会。", "hl": ["Neither can I"], "note": "否定也一样"}
   ]}
 ],
 "pitfalls": ["only 修饰主语时不倒装：Only he knows. （he 是主语）", "完全倒装时主语是代词不倒装：Here it is.（it 是代词）"],
 "mistakes": [
  {"wrong": "Only he does know the answer.", "right": "Only he knows the answer.", "why": "only 修饰主语，不倒装。"},
  {"wrong": "Here the bus comes.", "right": "Here comes the bus.", "why": "here 开头完全倒装。"}
 ],
 "selfcheck": [
  {"q": "Hardly ____ (had) I got home when it rained.", "a": "had", "why": "hardly 开头部分倒装。"},
  {"q": "I can swim. So ____ (can/does) my brother.", "a": "can", "why": "so + 助动词与上句一致。"}
 ],
 "source": "浙江专升本考纲·倒装 + VocaFlash ADHD 结构化重写"},
{
 "id": 19, "title": "强调句：It is…that…", "category": "句式·强调",
 "level": "进阶", "est_minutes": 7, "tags": ["强调句", "It is that", "强调"], "cefr": "B1",
 "formula": "It is/was + 被强调部分 + that/who + 其余 — 去掉框架句子依然完整",
 "sections": [
  {"t": "强调句公式", "rule": "It is/was + 被强调部分 + that/who + 其余部分。强调人可用 who，其余都用 that。",
   "examples": [
    {"en": "It was Tom who broke the window.", "cn": "是汤姆打破了窗户。", "hl": ["It was Tom who"], "note": "强调人 Tom"},
    {"en": "It is English that I like best.", "cn": "我最喜欢的是英语。", "hl": ["It is English that"], "note": "强调物用 that"}
   ]},
  {"t": "强调时间/地点也用 that", "rule": "强调时间、地点时不能用 when/where，只能用 that。",
   "examples": [
    {"en": "It was in 2020 that we met.", "cn": "我们是在 2020 年相遇的。", "hl": ["in 2020 that"], "note": "时间也用 that"},
    {"en": "It was in the park that I met her.", "cn": "我是在公园遇见她的。", "hl": ["in the park that"], "note": "地点也用 that"}
   ]},
  {"t": "强调 not...until", "rule": "It was not until...that... 表“直到…才…”。",
   "examples": [
    {"en": "It was not until midnight that he went to bed.", "cn": "他直到半夜才睡觉。", "hl": ["not until midnight that"], "note": "not until 结构"}
   ]},
  {"t": "判断是不是强调句", "rule": "去掉 It is/was...that 后句子完整就是强调句；不完整则不是（可能是主语从句）。",
   "examples": [
    {"en": "It is the book that I want.", "cn": "我要的是这本书。", "hl": [], "note": "去掉后 I want the book 完整，是强调句"},
    {"en": "It is important that we study hard.", "cn": "我们努力学习很重要。", "hl": [], "note": "去掉后不完整，是主语从句"}
   ]}
 ],
 "pitfalls": ["强调时间地点只能 that，不能用 when/where。", "强调句 vs 主语从句：看去掉 It is...that 后句子是否完整。"],
 "mistakes": [
  {"wrong": "It was in 2020 when we met.", "right": "It was in 2020 that we met.", "why": "强调时间用 that。"},
  {"wrong": "It was Tom which broke the window.", "right": "It was Tom who broke the window.", "why": "强调人用 who/that。"}
 ],
 "selfcheck": [
  {"q": "It was yesterday ____ I met him.", "a": "that", "why": "强调时间用 that。"},
  {"q": "____ (That/What) I want is peace.", "a": "What", "why": "这是主语从句不是强调句，what 做宾语。"}
 ],
 "source": "浙江专升本考纲·强调句 + VocaFlash ADHD 结构化重写"},
{
 "id": 20, "title": "反意疑问句：前肯后否，前否后肯", "category": "句式·反意",
 "level": "入门", "est_minutes": 6, "tags": ["反意疑问句", "反问", "tag question"], "cefr": "B1",
 "formula": "陈述 + 短问句：前肯后否、前否后肯 · 助动词/be/情态 + 代词主语",
 "sections": [
  {"t": "核心规则：前肯后否", "rule": "前半句肯定，后半句用否定；前半句否定，后半句用肯定。",
   "examples": [
    {"en": "You are a student, aren't you?", "cn": "你是学生，对吗？", "hl": ["aren't you"], "note": "前肯后否"},
    {"en": "You aren't tired, are you?", "cn": "你不累，对吗？", "hl": ["are you"], "note": "前否后肯"}
   ]},
  {"t": "实义动词怎么反问", "rule": "一般现在用 do/does；一般过去用 did。",
   "examples": [
    {"en": "He likes tea, doesn't he?", "cn": "他喜欢茶，对吗？", "hl": ["doesn't he"], "note": "三单 likes → doesn't"},
    {"en": "They went home, didn't they?", "cn": "他们回家了，对吗？", "hl": ["didn't they"], "note": "过去式 went → didn't"}
   ]},
  {"t": "特殊情况：Let's / there be / I am", "rule": "Let's 用 shall we；其他祈使用 will you；there be 反问用 there；I am 反问用 aren't I。",
   "examples": [
    {"en": "Let's go, shall we?", "cn": "我们走吧，好吗？", "hl": ["shall we"], "note": "Let's → shall we"},
    {"en": "Open the door, will you?", "cn": "开下门，好吗？", "hl": ["will you"], "note": "祈使句 → will you"},
    {"en": "There is a book, isn't there?", "cn": "有一本书，对吗？", "hl": ["isn't there"], "note": "there be → there"},
    {"en": "I am right, aren't I?", "cn": "我是对的，对吗？", "hl": ["aren't I"], "note": "I am → aren't I"}
   ]},
  {"t": "否定词开头算否定", "rule": "never, hardly, seldom, few, little, nothing 使前半句算否定，后半句用肯定。",
   "examples": [
    {"en": "He never smokes, does he?", "cn": "他从不抽烟，对吗？", "hl": ["does he"], "note": "never 算否定 → 后用肯定"}
   ]},
  {"t": "回答按事实", "rule": "按事实回答：yes 后接肯定，no 后接否定，别被中文带偏。",
   "examples": [
    {"en": "You aren't a teacher, are you? — Yes, I am.", "cn": "你不是老师吧？— 不，我是。", "hl": ["Yes, I am"], "note": "按事实：我是老师，所以 Yes"}
   ]}
 ],
 "pitfalls": ["hardly/never 等否定词使前半句算否定，后半句用肯定。", "Let's 用 shall we，但 Let us 用 will you。"],
 "mistakes": [
  {"wrong": "She seldom goes out, doesn't she?", "right": "She seldom goes out, does she?", "why": "seldom 算否定，后半句用肯定。"},
  {"wrong": "I am a student, amn't I?", "right": "I am a student, aren't I?", "why": "I am 的反意是 aren't I。"}
 ],
 "selfcheck": [
  {"q": "She seldom goes out, ____ she?", "a": "does", "why": "seldom 算否定，后用肯定 does。"},
  {"q": "Let's play, ____?", "a": "shall we", "why": "Let's 的反意是 shall we。"}
 ],
 "source": "浙江专升本考纲·反意疑问 + VocaFlash ADHD 结构化重写"},
]

# ---------- 合并写回 ----------
def main():
    old = json.loads(DATA.read_text(encoding="utf-8"))
    by_id = {t["id"]: t for t in old["tutorials"]}
    merged = []
    for v in V2:
        base = by_id.get(v["id"], {})
        item = dict(base)
        item.update({k: v[k] for k in ("formula", "sections", "pitfalls", "mistakes", "selfcheck")})
        merged.append(item)
    # 保留顺序：按 V2 顺序
    out = {"tutorials": merged}
    # 备份
    shutil.copy2(DATA, str(DATA) + ".bak_v2")
    DATA.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"grammar_tutorials.json v2 written: {len(merged)} tutorials, {DATA.stat().st_size} bytes")

if __name__ == "__main__":
    main()

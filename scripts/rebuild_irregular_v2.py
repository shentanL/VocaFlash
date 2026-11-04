# -*- coding: utf-8 -*-
"""终版重建 zsb_irregular.json：真题实测 + 教材补全双轨全覆盖"""
import json, re, sys
sys.stdout.reconfigure(encoding="utf-8")

exam_files = ["exam_bank.json","exam_2024_zj_full.json","exam_2025_zj_full.json","exam_full_zj.json"]
texts = []
for fn in exam_files:
    with open("backend/app/data/"+fn, encoding="utf-8") as f:
        d = json.load(f)
    texts.append(json.dumps(d, ensure_ascii=False))
FULL = "\n".join(texts).lower()

def parse(s):
    return [w.strip() for w in re.findall(r"[A-Za-z]+", s.lower()) if w.strip()]

def freq(forms):
    return sum(len(re.findall(r"\b"+re.escape(w)+r"\b", FULL)) for w in set(forms))

with open("backend/app/data/zsb_irregular.json", encoding="utf-8") as f:
    OLD = json.load(f)

# 旧组名 -> 新组名（统一标识「真题实测」）
_rename = {
  "高频不规则动词": "高频不规则动词（真题实测）",
  "高频不规则复数": "高频不规则复数（真题实测）",
  "不规则比较级/最高级": "不规则比较级/最高级（真题实测）",
}
for it in OLD:
    if it["group"] in _rename:
        it["group"] = _rename[it["group"]]

# 保留所有旧条目，但更新 bear 为 borne/born
for it in OLD:
    if it["en"].startswith("bear →"):
        it["en"] = "bear → bore → borne/born"
        it["zh"] = "忍受；承担；出生"
        it["tip"] = "ear→ore→orne；be born 出生"
        it["note"] = "bear-bore-borne/born。例句：I can't bear the noise. 我受不了这噪音。/ She was born in 2005. 她出生于 2005 年。"
        it["freq"] = freq(parse(it["en"]))
    else:
        it["freq"] = freq(parse(it["en"]))

# ---------- 新增真题命中动词 ----------
new_verbs = [
 {"en":"spring → sprang → sprung","zh":"跳；弹","tip":"i→a→u 三兄弟","note":"spring-sprang-sprung，和 sing/ring 一个套路。例句：The cat sprang onto the table. 猫跳上了桌子。","group":"高频不规则动词（真题实测）"},
 {"en":"saw → sawed → sawn","zh":"锯","tip":"规则过去式，-n 结尾分词","note":"saw 作名词是锯子，作动词是锯。例句：He sawed the wood in half. 他把木头锯成两半。","group":"高频不规则动词（真题实测）"},
 {"en":"grind → ground → ground","zh":"磨碎","tip":"i→ou→ou","note":"grind-ground-ground，和 find 一个套路。例句：She grinds coffee beans every morning. 她每天早上磨咖啡豆。","group":"高频不规则动词（真题实测）"},
 {"en":"rid → rid → rid","zh":"摆脱","tip":"三形相同","note":"rid-rid-rid，get rid of 摆脱。例句：We must get rid of bad habits. 我们必须改掉坏习惯。","group":"高频不规则动词（真题实测）"},
 {"en":"smell → smelt → smelt","zh":"闻","tip":"英式也可 smell-ed","note":"smell-smelt-smelt（英式）。例句：The flowers smell sweet. 这些花闻起来很香。","group":"高频不规则动词（真题实测）"},
 {"en":"withdraw → withdrew → withdrawn","zh":"撤回；取钱","tip":"draw 系列","note":"withdraw-withdrew-withdrawn，和 draw 一个套路。例句：He withdrew 100 yuan from the bank. 他从银行取了 100 元。","group":"高频不规则动词（真题实测）"},
 {"en":"undertake → undertook → undertaken","zh":"承担；从事","tip":"take 系列","note":"undertake-undertook-undertaken。例句：She undertook the task bravely. 她勇敢地承担了这个任务。","group":"高频不规则动词（真题实测）"},
 {"en":"spill → spilt → spilt","zh":"洒出","tip":"英式也可 spill-ed","note":"spill-spilt-spilt。例句：He spilt milk on the table. 他把牛奶洒在桌上。","group":"高频不规则动词（真题实测）"},
 {"en":"upset → upset → upset","zh":"使心烦；打翻","tip":"三形相同","note":"upset-upset-upset；形容词是难过的。例句：The bad news upset her. 坏消息让她很难过。","group":"高频不规则动词（真题实测）"},
 {"en":"leap → leapt → leapt","zh":"跳跃","tip":"英式也可 leap-ed","note":"leap-leapt-leapt（英式）。例句：The dog leapt over the wall. 狗跳过了墙。","group":"高频不规则动词（真题实测）"},
 {"en":"lean → leant → leant","zh":"倾斜；倚靠","tip":"英式也可 lean-ed","note":"lean-leant-leant，lean on 依靠。例句：He leant against the wall. 他靠在墙上。","group":"高频不规则动词（真题实测）"},
 {"en":"dwell → dwelt → dwelt","zh":"居住","tip":"英式也可 dwell-ed","note":"dwell-dwelt-dwelt，dwell on 反复想。例句：She dwelt on the past. 她一直想着过去。","group":"高频不规则动词（真题实测）"},
 {"en":"withstand → withstood → withstood","zh":"经受住","tip":"stand 系列","note":"withstand-withstood-withstood，和 stand 一个套路。例句：The bridge can withstand strong winds. 这座桥能经受住强风。","group":"高频不规则动词（真题实测）"},
 {"en":"breed → bred → bred","zh":"繁殖；饲养","tip":"ee→e→e，和 feed 一个套路","note":"breed-bred-bred。例句：They bred horses on the farm. 他们在农场养马。","group":"高频不规则动词（真题实测）"},
]
for it in new_verbs:
    it["freq"] = freq(parse(it["en"]))
    OLD.append(it)

# ---------- 教材补全动词（考纲词库内，真题暂未出现）----------
textbook_verbs = [
 {"en":"arise → arose → arisen","zh":"出现；升起","tip":"rise 系列","note":"arise-arose-arisen（问题/情况出现）。例句：Problems arose during the meeting. 会议期间出现了问题。"},
 {"en":"bid → bid → bid","zh":"出价","tip":"三形相同","note":"bid-bid-bid。例句：He bid 500 yuan for the vase. 他出价 500 元买那个花瓶。"},
 {"en":"bind → bound → bound","zh":"捆绑","tip":"i→ou→ou","note":"bind-bound-bound。例句：They bound the books together. 他们把书捆在一起。"},
 {"en":"bleed → bled → bled","zh":"流血","tip":"ee→e→e，和 feed 一个套路","note":"bleed-bled-bled。例句：His nose bled a lot. 他的鼻子流了很多血。"},
 {"en":"cast → cast → cast","zh":"投；投射","tip":"三形相同","note":"cast-cast-cast。例句：She cast a glance at me. 她瞥了我一眼。"},
 {"en":"creep → crept → crept","zh":"爬行","tip":"ee→e→e","note":"creep-crept-crept。例句：The cat crept into the room. 猫悄悄溜进房间。"},
 {"en":"dig → dug → dug","zh":"挖","tip":"i→u→u，和 stick 一个套路","note":"dig-dug-dug。例句：They dug a hole in the ground. 他们在地上挖了个洞。"},
 {"en":"flee → fled → fled","zh":"逃跑","tip":"ee→e→e","note":"flee-fled-fled。例句：People fled from the burning building. 人们从着火的大楼逃出来。"},
 {"en":"forbid → forbade → forbidden","zh":"禁止","tip":"三兄弟 i→a→i","note":"forbid-forbade-forbidden。例句：Smoking is forbidden here. 这里禁止吸烟。"},
 {"en":"forgive → forgave → forgiven","zh":"原谅","tip":"give 系列","note":"forgive-forgave-forgiven。例句：Please forgive me for being late. 请原谅我迟到。"},
 {"en":"freeze → froze → frozen","zh":"结冰","tip":"ee→o→o","note":"freeze-froze-frozen。例句：The lake froze in winter. 湖在冬天结冰了。"},
 {"en":"kneel → knelt → knelt","zh":"跪下","tip":"ee→e→e","note":"kneel-knelt-knelt。例句：He knelt down to pray. 他跪下祈祷。"},
 {"en":"sew → sewed → sewn","zh":"缝纫","tip":"规则过去式+-n","note":"sew-sewed-sewn。例句：She sewed a button on the shirt. 她给衬衫缝了个扣子。"},
 {"en":"shrink → shrank → shrunk","zh":"收缩","tip":"i→a→u 三兄弟","note":"shrink-shrank-shrunk。例句：The T-shirt shrank after washing. 这件 T 恤洗后缩水了。"},
 {"en":"sink → sank → sunk","zh":"下沉","tip":"i→a→u 三兄弟","note":"sink-sank-sunk。例句：The ship sank into the sea. 船沉入大海。"},
 {"en":"slide → slid → slid","zh":"滑行","tip":"i→i→i","note":"slide-slid-slid。例句：The children slid down the hill. 孩子们从山坡上滑下来。"},
 {"en":"sow → sowed → sown","zh":"播种","tip":"规则过去式+-n","note":"sow-sowed-sown。例句：Farmers sow seeds in spring. 农民在春天播种。"},
 {"en":"spin → spun → spun","zh":"旋转","tip":"i→u→u","note":"spin-spun-spun。例句：The wheel spun quickly. 轮子飞快地旋转。"},
 {"en":"spit → spat → spat","zh":"吐","tip":"i→a→a","note":"spit-spat-spat。例句：He spat on the ground. 他往地上吐了口痰。"},
 {"en":"split → split → split","zh":"分裂；劈开","tip":"三形相同","note":"split-split-split。例句：They split the bill. 他们平摊了账单。"},
 {"en":"spoil → spoilt → spoilt","zh":"宠坏；变质","tip":"英式也可 spoil-ed","note":"spoil-spoilt-spoilt。例句：The child is spoilt by his parents. 这孩子被父母宠坏了。"},
 {"en":"sting → stung → stung","zh":"刺；叮","tip":"i→u→u，和 stick 一个套路","note":"sting-stung-stung。例句：A bee stung him on the arm. 蜜蜂蜇了他的手臂。"},
 {"en":"swear → swore → sworn","zh":"发誓；咒骂","tip":"ear→ore→orn","note":"swear-swore-sworn。例句：He swore to tell the truth. 他发誓说真话。"},
 {"en":"sweep → swept → swept","zh":"打扫","tip":"ee→e→e","note":"sweep-swept-swept。例句：She swept the floor. 她扫地了。"},
 {"en":"swell → swelled → swollen","zh":"肿胀","tip":"规则过去式+-n","note":"swell-swelled-swollen。例句：His ankle swelled after the fall. 摔倒后他的脚踝肿了。"},
 {"en":"swing → swung → swung","zh":"摇摆","tip":"i→u→u","note":"swing-swung-swung。例句：The door swung open. 门一下子打开了。"},
 {"en":"thrust → thrust → thrust","zh":"猛推","tip":"三形相同","note":"thrust-thrust-thrust。例句：He thrust his hand into his pocket. 他把手伸进口袋。"},
 {"en":"weave → wove → woven","zh":"编织","tip":"ea→o→o","note":"weave-wove-woven。例句：She wove a basket. 她编了一个篮子。"},
 {"en":"weep → wept → wept","zh":"哭泣","tip":"ee→e→e","note":"weep-wept-wept。例句：She wept for joy. 她喜极而泣。"},
 {"en":"wind → wound → wound","zh":"缠绕","tip":"i→ou→ou，和 find 一个套路","note":"wind-wound-wound。例句：He wound the rope around the pole. 他把绳子绕在柱子上。"},
]
for it in textbook_verbs:
    it["group"] = "标准不规则动词·教材补全"
    it["freq"] = 0
    OLD.append(it)

# ---------- 复数 / 单复数 新条目 ----------
plurals_hit = [
 {"en":"person → people","zh":"人","tip":"特殊复数：person→people","note":"person 的复数不规则是 people（正式场合才用 persons）。例句：Many people attended the meeting. 很多人参加了会议。","group":"高频不规则复数（真题实测）"},
 {"en":"die → dice","zh":"骰子","tip":"特殊复数","note":"die 的复数是 dice。例句：We played with two dice. 我们用两个骰子玩游戏。","group":"高频不规则复数（真题实测）"},
 {"en":"penny → pence","zh":"便士","tip":"特殊复数","note":"penny 复数 pence（指金额）或 pennies（指硬币个数）。例句：It costs fifty pence. 它值 50 便士。","group":"高频不规则复数（真题实测）"},
 {"en":"dwarf → dwarves","zh":"矮人","tip":"f→ves","note":"dwarf 复数 dwarves（也可 dwarfs）。例句：Snow White met seven dwarves. 白雪公主遇到七个小矮人。","group":"高频不规则复数（真题实测）"},
 {"en":"hero → heroes","zh":"英雄","tip":"o→oes","note":"hero 复数加 -es：heroes。例句：They are national heroes. 他们是民族英雄。","group":"高频不规则复数（真题实测）"},
 {"en":"potato → potatoes","zh":"土豆","tip":"o→oes","note":"potato 复数加 -es：potatoes。例句：We grow potatoes in the field. 我们在地里种土豆。","group":"高频不规则复数（真题实测）"},
 {"en":"echo → echoes","zh":"回声","tip":"o→oes","note":"echo 复数加 -es：echoes。例句：The valley echoed with sound. 山谷回荡着声音。","group":"高频不规则复数（真题实测）"},
]
for it in plurals_hit:
    it["freq"] = freq(parse(it["en"]))
    OLD.append(it)

plurals_book = [
 {"en":"thief → thieves","zh":"小偷","tip":"f→ves","note":"thief 复数把 f 变 v 加 es：thieves。例句：The police caught two thieves. 警察抓住了两个小偷。"},
 {"en":"sheep → sheep","zh":"羊","tip":"单复数同形","note":"sheep 单复数同形：one sheep / many sheep。例句：There are many sheep on the hill. 山上有许多羊。"},
 {"en":"ox → oxen","zh":"公牛","tip":"特殊复数：加 -en","note":"ox 复数加 -en：oxen。例句：The oxen are pulling the cart. 牛在拉车。"},
 {"en":"goose → geese","zh":"鹅","tip":"oo→ee","note":"goose 复数 oo 变 ee：geese。例句：The geese are swimming in the lake. 鹅在湖里游泳。"},
 {"en":"glasses → glasses","zh":"眼镜","tip":"只用复数","note":"glasses（眼镜）只用复数，一副眼镜 a pair of glasses。例句：He wears glasses. 他戴着眼镜。"},
 {"en":"tomato → tomatoes","zh":"西红柿","tip":"o→oes","note":"tomato 复数加 -es：tomatoes。例句：I bought some tomatoes. 我买了一些西红柿。"},
]
for it in plurals_book:
    it["group"] = "复数·教材补全（真题暂未现）"
    it["freq"] = 0
    OLD.append(it)

acad_add = [
 {"en":"focus → foci","zh":"焦点","tip":"us→i","note":"focus 复数 foci（也可 focuses）。例句：The report focuses on education. 这份报告聚焦教育。","group":"学术名词复数（阅读高频）"},
 {"en":"syllabus → syllabi","zh":"教学大纲","tip":"us→i","note":"syllabus 复数 syllabi（也可 syllabuses）。例句：The teacher gave us the syllabus. 老师发了教学大纲。","group":"学术名词复数（阅读高频）"},
 {"en":"stimulus → stimuli","zh":"刺激物","tip":"us→i","note":"stimulus 复数 stimuli。例句：Light is a stimulus to plants. 光是植物的刺激物。","group":"学术名词复数（阅读高频）"},
 {"en":"emphasis → emphases","zh":"强调","tip":"is→es","note":"emphasis 复数 emphases。例句：The school puts emphasis on English. 学校重视英语。","group":"学术名词复数（阅读高频）"},
]
for it in acad_add:
    it["freq"] = freq(parse(it["en"]))
    OLD.append(it)

s_traps = [
 {"en":"news","zh":"新闻","tip":"形复实单：不加 s，谓语单数","note":"news 以 -s 结尾但不可数，谓语用单数。例句：The news is good. 这个消息很好。","group":"以 -s 结尾的陷阱名词（真题实测）"},
 {"en":"economics","zh":"经济学","tip":"学科名词：谓语单数","note":"economics 以 -s 结尾但谓语用单数。例句：Economics is my favorite subject. 经济学是我最喜欢的科目。","group":"以 -s 结尾的陷阱名词（真题实测）"},
 {"en":"physics","zh":"物理","tip":"学科名词：谓语单数","note":"physics 以 -s 结尾但谓语用单数。例句：Physics is not easy. 物理不容易。","group":"以 -s 结尾的陷阱名词（真题实测）"},
 {"en":"politics","zh":"政治","tip":"学科名词：谓语单数","note":"politics 以 -s 结尾但谓语用单数。例句：Politics is a complex field. 政治是一个复杂的领域。","group":"以 -s 结尾的陷阱名词（真题实测）"},
 {"en":"mathematics","zh":"数学","tip":"学科名词：谓语单数","note":"mathematics 以 -s 结尾但谓语用单数。例句：Mathematics is important. 数学很重要。","group":"以 -s 结尾的陷阱名词（真题实测）"},
 {"en":"statistics","zh":"统计学","tip":"学科单数；数据复数","note":"statistics 作学科谓语用单数，作数据用复数。例句：Statistics shows a rise in prices. 统计显示物价上涨。","group":"以 -s 结尾的陷阱名词（真题实测）"},
 {"en":"ethics","zh":"伦理学","tip":"学科名词：谓语单数","note":"ethics 以 -s 结尾但谓语用单数。例句：Ethics is a branch of philosophy. 伦理学是哲学的一个分支。","group":"以 -s 结尾的陷阱名词（真题实测）"},
 {"en":"scissors","zh":"剪刀","tip":"只用复数","note":"scissors 只用复数，一把剪刀 a pair of scissors。例句：These scissors are sharp. 这把剪刀很锋利。","group":"以 -s 结尾的陷阱名词（真题实测）"},
]
for it in s_traps:
    it["freq"] = freq(parse(it["en"]))
    OLD.append(it)

# ---------- 常考不可数名词（选词填空/单复数考点）----------
uncountable_cands = [
 ("information","信息","information 不可数，不加 s。一条信息 a piece of information。例句：The information is useful. 这个信息很有用。"),
 ("advice","建议","advice 不可数，不加 s。一条建议 a piece of advice。例句：Let me give you some advice. 我给你一些建议。"),
 ("knowledge","知识","knowledge 不可数，不加 s。例句：Knowledge is power. 知识就是力量。"),
 ("equipment","设备","equipment 不可数，不加 s。一件设备 a piece of equipment。例句：The lab equipment is new. 实验室设备是新的。"),
 ("furniture","家具","furniture 不可数，不加 s。一件家具 a piece of furniture。例句：The room has little furniture. 这个房间家具很少。"),
 ("money","钱","money 不可数，不加 s。例句：Money doesn't grow on trees. 钱不是树上长出来的。"),
 ("homework","作业","homework 不可数，不加 s。例句：I have a lot of homework today. 我今天有很多作业。"),
 ("weather","天气","weather 不可数，不加 s。例句：The weather is fine today. 今天天气很好。"),
 ("progress","进步","progress 不可数，不加 s。例句：She made great progress in English. 她在英语上进步很大。"),
 ("traffic","交通","traffic 不可数，不加 s。例句：The traffic is heavy in the morning. 早上交通很拥堵。"),
 ("luggage","行李","luggage 不可数，不加 s（美式 baggage）。例句：Where is my luggage? 我的行李在哪？"),
]
uncountable = []
for word, zh, note in uncountable_cands:
    h = freq([word])
    if h >= 1:
        uncountable.append({"en": word, "zh": zh, "tip": "不可数名词：不加 s", "note": note, "group": "常考不可数名词（不加 s）", "freq": h})
uncountable.sort(key=lambda x: -x["freq"])
for it in uncountable:
    OLD.append(it)

# ---------- 组装 + 排序 + 保存 ----------
order = ["高频不规则动词（真题实测）","标准不规则动词·教材补全","高频不规则复数（真题实测）",
         "复数·教材补全（真题暂未现）","单复数同形（真题高频）","学术名词复数（阅读高频）",
         "不规则比较级/最高级（真题实测）","以 -s 结尾的陷阱名词（真题实测）","常考不可数名词（不加 s）"]
def gkey(g):
    return order.index(g) if g in order else 99
OLD.sort(key=lambda x: (gkey(x["group"]), -x.get("freq", 0)))

with open("backend/app/data/zsb_irregular.json","w",encoding="utf-8") as f:
    json.dump(OLD, f, ensure_ascii=False, indent=2)

print("终版重建完成，总条数:", len(OLD))
by = {}
for it in OLD:
    by.setdefault(it["group"], []).append(it)
for g in order:
    if g in by:
        items = by[g]
        hits = [i["freq"] for i in items]
        print(f"  {g}: {len(items)} 条  命中 {min(hits)}~{max(hits)}")
# 校验：全部条目都有 freq
bad = [it["en"] for it in OLD if "freq" not in it]
print("缺 freq:", bad if bad else "无")

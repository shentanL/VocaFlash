# -*- coding: utf-8 -*-
"""重建 zsb_irregular.json：真题证据驱动 + 补齐高频缺失变形"""
import json, re, sys
sys.stdout.reconfigure(encoding="utf-8")

exam_files = ["exam_bank.json","exam_2024_zj_full.json","exam_2025_zj_full.json","exam_full_zj.json"]
texts = []
for fn in exam_files:
    with open("backend/app/data/"+fn, encoding="utf-8") as f:
        d = json.load(f)
    texts.append(json.dumps(d, ensure_ascii=False))
FULL = "\n".join(texts).lower()

def parse_forms(s):
    return [w.strip() for w in re.findall(r"[A-Za-z]+", s.lower()) if w.strip()]

def freq_of(forms):
    return sum(len(re.findall(r"\b"+re.escape(w)+r"\b", FULL)) for w in forms)

with open("backend/app/data/zsb_irregular.json", encoding="utf-8") as f:
    OLD = json.load(f)

DROP = {"thief → thieves","sheep → sheep","ox → oxen","goose → geese","glasses → glasses"}
MOVE_SAME = {"Chinese → Chinese","Japanese → Japanese","clothes → clothes","fish → fish","deer → deer","people → people"}

new_list = []
kept_plurals = []
kept_verbs = []
kept_comp = []
for it in OLD:
    en_norm = it["en"]
    if en_norm in DROP:
        continue
    it["freq"] = freq_of(parse_forms(it["en"]))
    if en_norm in MOVE_SAME:
        it["group"] = "单复数同形（真题高频）"
        new_list.append(it)
    elif it["group"] == "高频不规则复数":
        kept_plurals.append(it)
    elif it["group"] == "高频不规则动词":
        kept_verbs.append(it)
    elif it["group"] == "不规则比较级/最高级":
        kept_comp.append(it)
    else:
        new_list.append(it)

new_verbs = [
 {"en":"become → became → become","zh":"变得；成为","tip":"come 系列：过去分词同原形","note":"和 come 一样，过去分词和原形相同。例句：She became a teacher. 她成为了一名教师。","group":"高频不规则动词"},
 {"en":"cost → cost → cost","zh":"花费","tip":"原形/过去式/过去分词三同","note":"和 put/cut 一样三形相同。例句：The book cost me 20 yuan. 这本书花了我 20 元。","group":"高频不规则动词"},
 {"en":"cut → cut → cut","zh":"切；割","tip":"三形相同","note":"cut-cut-cut，跟 put 一个套路。例句：He cut the apple into halves. 他把苹果切成两半。","group":"高频不规则动词"},
 {"en":"show → showed → shown","zh":"展示","tip":"showed 过去式 / shown 过去分词","note":"过去式 showed，过去分词 shown。例句：The picture shows a beautiful city. 这张图展示了一座美丽的城市。","group":"高频不规则动词"},
 {"en":"set → set → set","zh":"设置；放置","tip":"三形相同","note":"set-set-set。例句：She set the table for dinner. 她摆好了餐桌。","group":"高频不规则动词"},
 {"en":"spread → spread → spread","zh":"传播；展开","tip":"三形相同","note":"spread-spread-spread。例句：The news spread quickly. 这个消息传播得很快。","group":"高频不规则动词"},
 {"en":"let → let → let","zh":"让","tip":"三形相同","note":"let-let-let，后接动词原形。例句：Let me help you. 让我来帮你。","group":"高频不规则动词"},
 {"en":"hit → hit → hit","zh":"打；击中","tip":"三形相同","note":"hit-hit-hit。例句：The ball hit the window. 球打中了窗户。","group":"高频不规则动词"},
 {"en":"build → built → built","zh":"建造","tip":"d 变 t","note":"build-built-built。例句：They built a new school. 他们建了一所新学校。","group":"高频不规则动词"},
 {"en":"deal → dealt → dealt","zh":"处理","tip":"ea 变 ea+t","note":"deal-dealt-dealt，deal with 处理。例句：How do you deal with stress? 你如何应对压力？","group":"高频不规则动词"},
 {"en":"rise → rose → risen","zh":"上升","tip":"i→o→i","note":"rise-rose-risen，不及物（自己升）。例句：Prices rose last year. 去年物价上涨了。","group":"高频不规则动词"},
 {"en":"wake → woke → woken","zh":"醒来","tip":"a→o→o","note":"wake-woke-woken，wake up 醒来。例句：I woke up at six. 我六点醒来。","group":"高频不规则动词"},
 {"en":"sing → sang → sung","zh":"唱","tip":"i→a→u 三兄弟","note":"sing-sang-sung，和 ring 一个套路。例句：She sang a beautiful song. 她唱了一首动听的歌。","group":"高频不规则动词"},
 {"en":"light → lit → lit","zh":"点燃；照亮","tip":"i 变 i","note":"light-lit-lit。例句：He lit a candle. 他点了一支蜡烛。","group":"高频不规则动词"},
 {"en":"quit → quit → quit","zh":"放弃；退出","tip":"三形相同","note":"quit-quit-quit。例句：He quit smoking last year. 他去年戒了烟。","group":"高频不规则动词"},
 {"en":"stick → stuck → stuck","zh":"粘住；卡住","tip":"i→u→u","note":"stick-stuck-stuck，be stuck in 被困在。例句：The car got stuck in the mud. 车陷在泥里了。","group":"高频不规则动词"},
 {"en":"draw → drew → drawn","zh":"画；拉","tip":"aw→ew→awn","note":"draw-drew-drawn。例句：She drew a picture of her family. 她画了一幅全家福。","group":"高频不规则动词"},
 {"en":"ride → rode → ridden","zh":"骑","tip":"i→o→i","note":"ride-rode-ridden。例句：He rode a bike to school. 他骑自行车上学。","group":"高频不规则动词"},
 {"en":"speed → sped → sped","zh":"加速","tip":"ee→e","note":"speed-sped-sped，speed up 加速。例句：The car sped away. 汽车飞驰而去。","group":"高频不规则动词"},
 {"en":"shut → shut → shut","zh":"关闭","tip":"三形相同","note":"shut-shut-shut。例句：Please shut the door. 请关上门。","group":"高频不规则动词"},
 {"en":"bite → bit → bitten","zh":"咬","tip":"i→i→i","note":"bite-bit-bitten。例句：The dog bit him on the leg. 狗咬了他的腿。","group":"高频不规则动词"},
 {"en":"awake → awoke → awoken","zh":"唤醒；醒来","tip":"和 wake 一样 a→o→o","note":"awake-awoke-awoken；形容词 awake 表示醒着的。例句：She awoke early. 她醒得很早。","group":"高频不规则动词"},
 {"en":"shoot → shot → shot","zh":"射击；拍摄","tip":"oo→o→o","note":"shoot-shot-shot。例句：He shot a photo of the sunset. 他拍了一张日落照片。","group":"高频不规则动词"},
 {"en":"dream → dreamt → dreamt","zh":"做梦","tip":"英式也可 dream-ed","note":"dream-dreamt-dreamt（英式）。例句：I dreamt about my childhood. 我梦到了童年。","group":"高频不规则动词"},
 {"en":"blow → blew → blown","zh":"吹","tip":"ow→ew→own","note":"blow-blew-blown，和 grow 一个套路。例句：The wind blew all night. 风刮了一整夜。","group":"高频不规则动词"},
 {"en":"overcome → overcame → overcome","zh":"克服","tip":"come 系列","note":"overcome-overcame-overcome。例句：She overcame many difficulties. 她克服了许多困难。","group":"高频不规则动词"},
 {"en":"bear → bore → borne","zh":"忍受；承担","tip":"ear→ore→orne","note":"bear-bore-borne。例句：I can't bear the noise. 我受不了这噪音。","group":"高频不规则动词"},
 {"en":"mistake → mistook → mistaken","zh":"弄错","tip":"take 系列","note":"mistake-mistook-mistaken，be mistaken 错了。例句：I mistook him for his brother. 我把他误认成他哥哥了。","group":"高频不规则动词"},
 {"en":"burst → burst → burst","zh":"爆发；冲","tip":"三形相同","note":"burst-burst-burst，burst into tears 突然大哭。例句：She burst into tears. 她突然哭了起来。","group":"高频不规则动词"},
 {"en":"broadcast → broadcast → broadcast","zh":"广播","tip":"三形相同","note":"broadcast-broadcast-broadcast。例句：The game was broadcast live. 比赛进行了直播。","group":"高频不规则动词"},
 {"en":"seek → sought → sought","zh":"寻找","tip":"ee→ough→ough","note":"seek-sought-sought。例句：They sought help from the police. 他们向警方求助。","group":"高频不规则动词"},
 {"en":"hurt → hurt → hurt","zh":"伤害","tip":"三形相同","note":"hurt-hurt-hurt。例句：My legs hurt. 我的腿疼。","group":"高频不规则动词"},
 {"en":"hide → hid → hidden","zh":"躲藏","tip":"i→i→i(den)","note":"hide-hid-hidden。例句：The cat hid under the bed. 猫躲在床底下。","group":"高频不规则动词"},
 {"en":"feed → fed → fed","zh":"喂养","tip":"ee→e→e","note":"feed-fed-fed。例句：She fed the birds. 她喂了鸟。","group":"高频不规则动词"},
 {"en":"steal → stole → stolen","zh":"偷","tip":"ea→o→o","note":"steal-stole-stolen。例句：Someone stole his bike. 有人偷了他的自行车。","group":"高频不规则动词"},
 {"en":"burn → burnt → burnt","zh":"燃烧","tip":"英式也可 burn-ed","note":"burn-burnt-burnt（英式）。例句：The house burnt down. 房子烧毁了。","group":"高频不规则动词"},
 {"en":"hang → hung → hung","zh":"悬挂","tip":"a→u→u","note":"hang-hung-hung（悬挂）；绞死是规则 hanged。例句：She hung the picture on the wall. 她把画挂在墙上。","group":"高频不规则动词"},
 {"en":"tear → tore → torn","zh":"撕破","tip":"ear→ore→orn","note":"tear-tore-torn。例句：He tore the letter into pieces. 他把信撕碎了。","group":"高频不规则动词"},
 {"en":"strike → struck → struck","zh":"打击；罢工","tip":"i→u→u","note":"strike-struck-struck。例句：The clock struck twelve. 钟敲了十二下。","group":"高频不规则动词"},
 {"en":"ring → rang → rung","zh":"（铃）响","tip":"i→a→u","note":"ring-rang-rung，和 sing 一个套路。例句：The phone rang twice. 电话响了两次。","group":"高频不规则动词"},
 {"en":"beat → beat → beaten","zh":"打败；敲打","tip":"过去式同原形","note":"beat-beat-beaten。例句：Our team beat theirs. 我们队打败了他们队。","group":"高频不规则动词"},
 {"en":"bend → bent → bent","zh":"弯曲","tip":"e→e→e","note":"bend-bent-bent。例句：She bent down to pick it up. 她弯腰捡起它。","group":"高频不规则动词"},
 {"en":"fit → fit → fit","zh":"适合","tip":"三形相同（美式）","note":"fit-fit-fit（美式；英式 fitted）。例句：The shoes fit me well. 这双鞋很合我的脚。","group":"高频不规则动词"},
 {"en":"bet → bet → bet","zh":"打赌","tip":"三形相同","note":"bet-bet-bet。例句：I bet he will win. 我打赌他会赢。","group":"高频不规则动词"},
 {"en":"shake → shook → shaken","zh":"摇动","tip":"a→oo→a","note":"shake-shook-shaken。例句：He shook his head. 他摇了摇头。","group":"高频不规则动词"},
 {"en":"shine → shone → shone","zh":"照耀","tip":"i→o→o","note":"shine-shone-shone。例句：The sun shone brightly. 阳光明媚。","group":"高频不规则动词"},
 {"en":"spell → spelt → spelt","zh":"拼写","tip":"英式也可 spell-ed","note":"spell-spelt-spelt（英式）。例句：How do you spell your name? 你的名字怎么拼？","group":"高频不规则动词"},
 {"en":"lay → laid → laid","zh":"放置（及物）","tip":"和 lie 区分","note":"lay-laid-laid（放置，及物，后面接东西）。例句：He laid the book on the desk. 他把书放在桌上。","group":"高频不规则动词"},
 {"en":"lie → lay → lain","zh":"躺（不及物）","tip":"和 lay 区分","note":"lie-lay-lain（躺，不及物）；撒谎是规则 lie-lied-lied。例句：He lay on the bed all day. 他整天躺在床上。","group":"高频不规则动词"},
]
for it in new_verbs:
    it["freq"] = freq_of(parse_forms(it["en"]))
    kept_verbs.append(it)

new_acad = [
 {"en":"medium → media","zh":"媒介","tip":"um→a","note":"medium 复数 media，大众传媒用 media。例句：Social media changes our life. 社交媒体改变我们的生活。","group":"学术名词复数（阅读高频）"},
 {"en":"bacterium → bacteria","zh":"细菌","tip":"um→a","note":"bacterium 复数 bacteria，通常用复数。例句：Bacteria can cause diseases. 细菌会导致疾病。","group":"学术名词复数（阅读高频）"},
 {"en":"datum → data","zh":"数据","tip":"um→a","note":"datum 单数，data 复数（现在常作不可数）。例句：The data shows a clear trend. 数据显示了明显的趋势。","group":"学术名词复数（阅读高频）"},
 {"en":"crisis → crises","zh":"危机","tip":"is→es","note":"crisis 复数 crises，读 /ˈkraɪsiːz/。例句：The country faced an economic crisis. 这个国家面临经济危机。","group":"学术名词复数（阅读高频）"},
 {"en":"basis → bases","zh":"基础","tip":"is→es","note":"basis 复数 bases，on the basis of 基于。例句：We make decisions on the basis of facts. 我们基于事实做决定。","group":"学术名词复数（阅读高频）"},
 {"en":"phenomenon → phenomena","zh":"现象","tip":"on→a","note":"phenomenon 复数 phenomena。例句：This is a common natural phenomenon. 这是一种常见的自然现象。","group":"学术名词复数（阅读高频）"},
 {"en":"analysis → analyses","zh":"分析","tip":"is→es","note":"analysis 复数 analyses，读 /əˈnæləsiːz/。例句：The analyses show different results. 这些分析显示了不同结果。","group":"学术名词复数（阅读高频）"},
 {"en":"index → indices","zh":"指数；索引","tip":"ex→ices","note":"index 复数 indices（学术）或 indexes（日常）。例句：The indices of prices rose. 物价指数上升了。","group":"学术名词复数（阅读高频）"},
]
for it in new_acad:
    it["freq"] = freq_of(parse_forms(it["en"]))
    new_list.append(it)

new_same = [
 {"en":"means → means","zh":"方法；手段","tip":"单复数同形","note":"by means of 通过…方式；means 单复数同形。例句：Language is a means of communication. 语言是交流的手段。","group":"单复数同形（真题高频）"},
 {"en":"species → species","zh":"物种","tip":"单复数同形","note":"species 单复数同形，a species of 一种。例句：This species is in danger. 这个物种濒临灭绝。","group":"单复数同形（真题高频）"},
 {"en":"police → police","zh":"警察（总称）","tip":"集合名词","note":"police 集合名词，用复数动词；一个警察 a policeman。例句：The police are investigating the case. 警方正在调查此案。","group":"单复数同形（真题高频）"},
 {"en":"series → series","zh":"系列","tip":"单复数同形","note":"a series of 一系列。例句：A series of events happened. 发生了一系列事件。","group":"单复数同形（真题高频）"},
 {"en":"cattle → cattle","zh":"牛（总称）","tip":"集合名词","note":"cattle 牛的总称，用复数动词。例句：The cattle are grazing in the field. 牛在田野里吃草。","group":"单复数同形（真题高频）"},
]
for it in new_same:
    it["freq"] = freq_of(parse_forms(it["en"]))
    new_list.append(it)

new_list += kept_plurals + kept_verbs + kept_comp

order = ["高频不规则动词","高频不规则复数","单复数同形（真题高频）","学术名词复数（阅读高频）","不规则比较级/最高级"]
def gkey(g):
    return order.index(g) if g in order else 99
new_list.sort(key=lambda x: (gkey(x["group"]), -x["freq"]))

with open("backend/app/data/zsb_irregular.json","w",encoding="utf-8") as f:
    json.dump(new_list, f, ensure_ascii=False, indent=2)

print("重建完成，总条数:", len(new_list))
by = {}
for it in new_list:
    by.setdefault(it["group"], []).append(it)
for g in order:
    if g in by:
        items = by[g]
        print(f"  {g}: {len(items)} 条  命中区间 {min(i['freq'] for i in items)}~{max(i['freq'] for i in items)}")
zero_f = [it["en"] for it in new_list if it["freq"]==0]
print("仍为 0 命中的条目:", zero_f if zero_f else "无")

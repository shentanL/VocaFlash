# -*- coding: utf-8 -*-
"""穷尽审计：对照标准不规则动词全表 + 复数特殊规则，核对当前 zsb_irregular.json 覆盖"""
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
    CUR = json.load(f)
have = set()
for it in CUR:
    have.update(parse(it["en"]))

# ============ 1) 标准不规则动词全表（比上次更全，含所有变体）============
all_verbs = [
 "arise arose arisen","awake awoke awoken","be was/were been","bear bore borne/born","beat beat beaten",
 "become became become","begin began begun","bend bent bent","bet bet bet","bid bid bid","bind bound bound",
 "bite bit bitten","bleed bled bled","blow blew blown","break broke broken","breed bred bred",
 "bring brought brought","broadcast broadcast broadcast","build built built","burn burnt burnt",
 "burst burst burst","buy bought bought","cast cast cast","catch caught caught","choose chose chosen",
 "cling clung clung","come came come","cost cost cost","creep crept crept","cut cut cut","deal dealt dealt",
 "dig dug dug","do did done","draw drew drawn","dream dreamt dreamt","drink drank drunk","drive drove driven",
 "dwell dwelt dwelt","eat ate eaten","fall fell fallen","feed fed fed","feel felt felt","fight fought fought",
 "find found found","flee fled fled","fling flung flung","fly flew flown","forbid forbade forbidden",
 "forget forgot forgotten","forgive forgave forgiven","forsake forsook forsaken","freeze froze frozen",
 "get got got","give gave given","go went gone","grind ground ground","grow grew grown","hang hung hung",
 "have had had","hear heard heard","hide hid hidden","hit hit hit","hold held held","hurt hurt hurt",
 "keep kept kept","kneel knelt knelt","know knew known","lay laid laid","lead led led","lean leant leant",
 "leap leapt leapt","learn learnt learnt","leave left left","lend lent lent","let let let","lie lay lain",
 "light lit lit","lose lost lost","make made made","mean meant meant","meet met met","mistake mistook mistaken",
 "overcome overcame overcome","overhear overheard overheard","overthrow overthrew overthrown","pay paid paid",
 "put put put","quit quit quit","read read read","rid rid rid","ride rode ridden","ring rang rung",
 "rise rose risen","run ran run","saw sawed sawn","say said said","see saw seen","seek sought sought",
 "sell sold sold","send sent sent","set set set","sew sewed sewn","shake shook shaken","shine shone shone",
 "shoot shot shot","show showed shown","shrink shrank shrunk","shut shut shut","sing sang sung",
 "sink sank sunk","sit sat sat","sleep slept slept","slide slid slid","sling slung slung","smell smelt smelt",
 "sow sowed sown","speak spoke spoken","speed sped sped","spell spelt spelt","spend spent spent",
 "spill spilt spilt","spin spun spun","spit spat spat","split split split","spoil spoilt spoilt",
 "spread spread spread","spring sprang sprung","stand stood stood","steal stole stolen","stick stuck stuck",
 "sting stung stung","stride strode stridden","strike struck struck","strive strove striven","swear swore sworn",
 "sweep swept swept","swell swelled swollen","swim swam swum","swing swung swung","take took taken",
 "teach taught taught","tear tore torn","tell told told","think thought thought","throw threw thrown",
 "thrust thrust thrust","tread trod trodden","understand understood understood","undertake undertook undertaken",
 "uphold upheld upheld","upset upset upset","wake woke woken","wear wore worn","weave wove woven",
 "weep wept wept","win won won","wind wound wound","withdraw withdrew withdrawn","withhold withheld withheld",
 "withstand withstood withstood","wring wrung wrung","write wrote written",
]
print("===== 标准不规则动词全表缺失项（真题命中>=1 应补）=====")
missing_verbs = []
for s in all_verbs:
    forms = parse(s)
    h = freq(forms)
    miss = [w for w in forms if w not in have]
    if miss and h >= 1:
        missing_verbs.append((h, s))
missing_verbs.sort(reverse=True)
for h, s in missing_verbs:
    print(f"{h:6d}  {s}")
print("缺失且命中>=1 数量:", len(missing_verbs))
print()
print("===== 标准不规则动词·真题0命中（教材级，可选补全）=====")
zero_verbs = []
for s in all_verbs:
    forms = parse(s)
    h = freq(forms)
    miss = [w for w in forms if w not in have]
    if miss and h == 0:
        zero_verbs.append(s)
print(len(zero_verbs), "个:", ", ".join(sorted(zero_verbs)))

# ============ 2) 复数特殊规则 ============
# -f/-fe -> ves
f_ves = ["calf calves","half halves","knife knives","leaf leaves","life lives","loaf loaves",
 "self selves","shelf shelves","wife wives","wolf wolves","thief thieves","sheaf sheaves",
 "scarf scarves","hoof hooves","dwarf dwarves","elf elves","wharf wharves"]
# -o -> oes
o_oes = ["hero heroes","potato potatoes","tomato tomatoes","echo echoes","negro negroes",
 "volcano volcanoes","torpedo torpedoes","veto vetoes","embargo embargoes"]
# 拉丁/希腊复数（补全上次遗漏）
latin = ["criterion criteria","phenomenon phenomena","curriculum curricula","bacterium bacteria",
 "medium media","datum data","crisis crises","basis bases","analysis analyses","thesis theses",
 "index indices","appendix appendices","formula formulae","cactus cacti","fungus fungi",
 "nucleus nuclei","syllabus syllabi","stimulus stimuli","alumnus alumni","stratum strata",
 "corpus corpora","genus genera","axis axes","diagnosis diagnoses","emphasis emphases",
 "hypothesis hypotheses","parenthesis parentheses","synthesis syntheses","oasis oases",
 "radius radii","focus foci","memorandum memoranda","erratum errata","ovum ova","larva larvae",
 "vertebra vertebrae","matrix matrices","vertex vertices","criterion criteria","automaton automata"]
# 单复数同形（补全）
same = ["aircraft aircraft","bison bison","cod cod","deer deer","fish fish","means means",
 "offspring offspring","salmon salmon","series series","sheep sheep","shrimp shrimp",
 "species species","swine swine","trout trout","Chinese Chinese","Japanese Japanese",
 "police police","cattle cattle","clothes clothes","people people","glasses glasses",
 "scissors scissors","trousers trousers","pants pants","shorts shorts","jeans jeans",
 "headquarters headquarters","news news","physics physics","mathematics mathematics",
 "economics economics","statistics statistics","ethics ethics","politics politics",
 "athletics athletics","gymnastics gymnastics","linguistics linguistics"]
# 特殊单复数
special = ["child children","man men","woman women","foot feet","tooth teeth","goose geese",
 "mouse mice","ox oxen","louse lice","penny pence","person people","die dice"]

print()
print("===== 复数规则·真题命中>=1 且当前缺失 =====")
missing_pl = []
for s in f_ves + o_oes + latin + same + special:
    forms = parse(s)
    h = freq(forms)
    miss = [w for w in forms if w not in have]
    if miss and h >= 1:
        missing_pl.append((h, s))
missing_pl.sort(reverse=True)
for h, s in missing_pl:
    print(f"{h:6d}  {s}")
print("缺失且命中>=1 数量:", len(missing_pl))

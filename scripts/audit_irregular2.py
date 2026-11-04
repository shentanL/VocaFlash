# -*- coding: utf-8 -*-
import json, re, sys
sys.stdout.reconfigure(encoding="utf-8")

exam_files = ["exam_bank.json","exam_2024_zj_full.json","exam_2025_zj_full.json","exam_full_zj.json"]
texts = []
for fn in exam_files:
    with open("backend/app/data/"+fn, encoding="utf-8") as f:
        d = json.load(f)
    texts.append(json.dumps(d, ensure_ascii=False))
full = "\n".join(texts).lower()

def count_hits(forms):
    return sum(len(re.findall(r"\b"+re.escape(w)+r"\b", full)) for w in forms)

irr_verbs = [
 "arise arose arisen","awake awoke awoken","be was/were been","bear bore borne","beat beat beaten",
 "become became become","begin began begun","bend bent bent","bet bet bet","bind bound bound",
 "bite bit bitten","bleed bled bled","blow blew blown","break broke broken","bring brought brought",
 "broadcast broadcast broadcast","build built built","burn burnt burnt","burst burst burst",
 "buy bought bought","catch caught caught","choose chose chosen","come came come","cost cost cost",
 "cut cut cut","deal dealt dealt","dig dug dug","do did done","draw drew drawn","dream dreamt dreamt",
 "drink drank drunk","drive drove driven","eat ate eaten","fall fell fallen","feed fed fed",
 "feel felt felt","fight fought fought","find found found","fit fit fit","fly flew flown",
 "forbid forbade forbidden","forget forgot forgotten","forgive forgave forgiven","freeze froze frozen",
 "get got got","give gave given","go went gone","grow grew grown","hang hung hung","have had had",
 "hear heard heard","hide hid hidden","hit hit hit","hold held held","hurt hurt hurt","keep kept kept",
 "kneel knelt knelt","know knew known","lay laid laid","lead led led","learn learnt learnt",
 "leave left left","lend lent lent","let let let","lie lay lain","light lit lit","lose lost lost",
 "make made made","mean meant meant","meet met met","mistake mistook mistaken","overcome overcame overcome",
 "pay paid paid","put put put","quit quit quit","read read read","ride rode ridden","ring rang rung",
 "rise rose risen","run ran run","say said said","see saw seen","seek sought sought","sell sold sold",
 "send sent sent","set set set","shake shook shaken","shine shone shone","shoot shot shot",
 "show showed shown","shut shut shut","sing sang sung","sink sank sunk","sit sat sat","sleep slept slept",
 "slide slid slid","speak spoke spoken","speed sped sped","spell spelt spelt","spend spent spent",
 "spread spread spread","stand stood stood","steal stole stolen","stick stuck stuck","strike struck struck",
 "swear swore sworn","sweep swept swept","swim swam swum","swing swung swung","take took taken",
 "teach taught taught","tear tore torn","tell told told","think thought thought","throw threw thrown",
 "understand understood understood","wake woke woken","wear wore worn","weep wept wept","win won won",
 "wind wound wound","write wrote written",
]
irr_plurals = [
 "man men","woman women","child children","foot feet","tooth teeth","goose geese","mouse mice",
 "ox oxen","sheep sheep","fish fish","deer deer","life lives","wife wives","knife knives",
 "half halves","leaf leaves","self selves","shelf shelves","wolf wolves","thief thieves",
 "Chinese Chinese","Japanese Japanese","clothes clothes","glasses glasses","people people",
 "phenomenon phenomena","criterion criteria","datum data","medium media","analysis analyses",
 "basis bases","crisis crises","thesis theses","index indices","appendix appendices",
 "formula formulae","curriculum curricula","bacterium bacteria","species species","series series",
 "means means","aircraft aircraft","cattle cattle","police police",
]
irr_comp = [
 "good better best","well better best","bad worse worst","badly worse worst","many more most",
 "much more most","little less least","far farther/further farthest/furthest",
 "old older/elder oldest/eldest","late later/latter latest/last",
]

def parse_forms(s):
    return [w.strip() for w in re.findall(r"[A-Za-z]+", s.lower())]

current = set()
with open("backend/app/data/zsb_irregular.json", encoding="utf-8") as f:
    for item in json.load(f):
        for w in parse_forms(item["en"]):
            current.add(w)

print("===== 真题高频但当前缺失的变形（候选补充）=====")
cand = []
for s in irr_verbs + irr_plurals + irr_comp:
    forms = parse_forms(s)
    hit = count_hits(forms)
    missing = [w for w in forms if w not in current]
    if missing:
        cand.append((hit, s, len(missing)))
cand.sort(reverse=True)
for hit, s, nm in cand:
    print(f"{hit:6d}  {s}")
print("\n候选总数:", len(cand))

# -*- coding: utf-8 -*-
"""为教程 21-28 各补 5 道随堂练习。"""
import json
from pathlib import Path

P = Path(__file__).resolve().parent.parent / "backend" / "app" / "data" / "grammar_tutorial_exercises.json"
data = json.loads(P.read_text(encoding="utf-8"))
exs = data["exercises"]
existing = {(e["tutorial_id"], e["no"]) for e in exs}

def choice(tid, no, stem, opts, answer, explanation, hint, diff, link=None):
    return {"tutorial_id": tid, "no": no, "type": "choice", "stem": stem,
            "answer": answer, "explanation": explanation, "hint": hint,
            "link_category": link, "options": opts, "difficulty": diff}

def fill(tid, no, stem, answer, explanation, hint, diff, link=None):
    return {"tutorial_id": tid, "no": no, "type": "fill", "stem": stem,
            "answer": answer, "explanation": explanation, "hint": hint,
            "link_category": link, "options": [], "difficulty": diff}

NEW = []

# T21 情态动词
NEW += [
 choice(21,1,"You ____ smoke in the hospital. It's not allowed.",
  ["A. mustn't","B. don't have to","C. needn't","D. can't"],
  "A","mustn't 表示“禁止”，吸烟在医院是被禁止的。","禁止用 mustn't，不必用 don't have to。",2,"动词·情态"),
 choice(21,2,"He ____ speak three languages when he was young.",
  ["A. can","B. could","C. may","D. must"],
  "B","could 是 can 的过去式，表示过去的能力。","表示过去能力用 could。",1,"动词·情态"),
 choice(21,3,"You ____ finish the work today; you can do it tomorrow.",
  ["A. mustn't","B. don't have to","C. can't","D. shouldn't"],
  "B","明天再做也可以，说明“不必”今天完成，用 don't have to。","不必做用 don't have to。",2,"动词·情态"),
 fill(21,4,"She ____ (can) swim very well when she was five.","could",
  "时间是过去，can 的过去式是 could。","过去能力用 could。",1,"动词·情态"),
 choice(21,5,"He ____ be at home now, because the light is on.",
  ["A. must","B. can't","C. mustn't","D. needn't"],
  "A","灯亮着，所以“一定”在家，肯定推测用 must。","肯定推测用 must，否定推测用 can't。",2,"动词·情态"),
]
# T22 条件句
NEW += [
 choice(22,1,"If it ____ tomorrow, we will cancel the picnic.",
  ["A. rains","B. will rain","C. rained","D. would rain"],
  "A","第一条件句从句用一般现在表将来：If it rains。","主将从现：从句不用 will。",1,"句式·条件"),
 choice(22,2,"If I ____ you, I would accept the offer.",
  ["A. am","B. was","C. were","D. be"],
  "C","与现在事实相反的第二条件句，be 一律用 were。","虚拟语气 be 用 were。",1,"句式·条件"),
 choice(22,3,"If she had studied harder, she ____ the exam.",
  ["A. passed","B. would pass","C. would have passed","D. had passed"],
  "C","与过去事实相反的第三条件句：主句 would have done。","第三条件句 would have + 过去分词。",2,"句式·条件"),
 fill(22,4,"If you heat water to 100 degrees, it ____ (boil).","boils",
  "零条件句表客观真理，主从句都用一般现在时。","客观真理用一般现在时。",1,"句式·条件"),
 choice(22,5,"____ I known the truth, I would have told you.",
  ["A. If","B. Had","C. Were","D. Should"],
  "B","had 提前省略 if 的倒装：Had I known = If I had known。","had 提前省略 if。",3,"句式·条件"),
]
# T23 间接引语
NEW += [
 choice(23,1,"She said she ____ a good time at the party.",
  ["A. has","B. had","C. has had","D. is having"],
  "B","直接引语“I am having”转述时态退格为过去：she had。","转述时态退一格。",2,"句式·引语"),
 choice(23,2,"He asked me ____ I liked music.",
  ["A. that","B. if","C. what","D. where"],
  "B","一般疑问句转述用 if/whether 连接。","一般疑问转述用 if。",1,"句式·引语"),
 choice(23,3,"The teacher told us ____ late for class.",
  ["A. don't be","B. not to be","C. to not be","D. not be"],
  "B","祈使句否定转述：tell sb not to do。","否定祈使转述用 not to do。",2,"句式·引语"),
 fill(23,4,"“I will call you,” she said. → She said she ____ call me.","would",
  "will 转述时退格为 would。","will→would。",1,"句式·引语"),
 choice(23,5,"He said the earth ____ around the sun.",
  ["A. goes","B. went","C. has gone","D. had gone"],
  "A","转述客观真理时态不变，用一般现在时。","客观真理时态不变。",2,"句式·引语"),
]

# T24 疑问句
NEW += [
 choice(24,1,"____ you ever been to Shanghai?",
  ["A. Have","B. Do","C. Are","D. Did"],
  "A","ever 是现在完成时标志词，用 Have you ever been。","现在完成时用 have。",1,"句式·疑问"),
 choice(24,2,"____ is the nearest hospital? — About 2 kilometers away.",
  ["A. How long","B. How far","C. How often","D. How soon"],
  "B","回答是距离，问距离用 How far。","问距离用 how far。",1,"句式·疑问"),
 choice(24,3,"You are a teacher, ____?",
  ["A. are you","B. aren't you","C. don't you","D. isn't it"],
  "B","前肯后否：You are... aren't you?","反意疑问句前肯后否。",1,"句式·疑问"),
 fill(24,4,"Who ____ (break) the window yesterday?","broke",
  "问主语的特殊疑问句语序不变，直接用过去式 broke。","问主语不用助动词。",2,"句式·疑问"),
 choice(24,5,"Could you tell me ____?",
  ["A. where is the station","B. where the station is","C. where was the station","D. where the station was"],
  "B","间接问句用陈述语序：where the station is。","间接问句陈述语序。",2,"句式·疑问"),
]
# T25 词序与副词
NEW += [
 choice(25,1,"She ____ late for school.",
  ["A. often is","B. is often","C. often does","D. does often"],
  "B","频度副词放在 be 动词之后：is often。","频度副词 be 后。",1,"词法·语序"),
 choice(25,2,"He bought a ____ car last week.",
  ["A. red big","B. big red","C. big red new","D. new red big"],
  "B","多个形容词：大小在颜色前，a big red car。","形容词顺序：大小→颜色。",2,"词法·语序"),
 choice(25,3,"They ____ to the cinema on Sundays.",
  ["A. usually go","B. go usually","C. usually goes","D. goes usually"],
  "A","频度副词放在实义动词前：usually go；主语 they 用原形。","频度副词实义动词前。",1,"词法·语序"),
 choice(25,4,"It is ____ hot today that we can't go out.",
  ["A. so","B. such","C. such a","D. too much"],
  "A","so + 形容词 + that 从句：so hot that。","so + 形容词。",2,"词法·语序"),
 fill(25,5,"正确语序：a ____ (wooden old) chair。","old wooden",
  "新旧在材料前：old wooden chair。","形容词顺序：新旧→材料。",2,"词法·语序"),
]
# T26 限定词
NEW += [
 choice(26,1,"____ of my parents are teachers.",
  ["A. Both","B. Either","C. Neither","D. Each"],
  "A","父母是两者，谓语 are 是复数，用 Both。","both 两者都+复数。",1,"词法·限定词"),
 choice(26,2,"I have two brothers. One is a doctor, ____ is a teacher.",
  ["A. another","B. other","C. the other","D. others"],
  "C","两者中的另一个用 the other。","两者中另一个 the other。",1,"词法·限定词"),
 choice(26,3,"There is ____ water in the glass. Drink it.",
  ["A. a few","B. few","C. a little","D. little"],
  "C","水不可数，且“有一点可以喝”，用 a little。","a little + 不可数。",1,"词法·限定词"),
 choice(26,4,"It is ____ good news that everyone is excited.",
  ["A. so","B. such","C. such a","D. so a"],
  "B","news 不可数，such + 形容词 + 不可数名词，不加 a。","such + 名词。",2,"词法·限定词"),
 fill(26,5,"____ (Each/Every) of the students has a dictionary.","Each",
  "each 可接 of 短语，every 不能。","each + of。",2,"词法·限定词"),
]

# T27 There/It 句型
NEW += [
 choice(27,1,"There ____ a book and two pens on the desk.",
  ["A. is","B. are","C. have","D. has"],
  "A","There be 就近原则，最近的名词 a book 是单数，用 is。","就近原则。",1,"句式·句型"),
 choice(27,2,"It is important ____ English well.",
  ["A. learn","B. learning","C. to learn","D. learned"],
  "C","It is + adj + to do：真正主语是 to learn。","It is + adj + to do。",1,"句式·句型"),
 choice(27,3,"— I can play the piano. — ____.",
  ["A. So I can","B. So can I","C. Neither can I","D. So do I"],
  "B","“我也会”用倒装：So can I。","So + 情态动词 + 主语。",1,"句式·句型"),
 fill(27,4,"There ____ (be) many trees in the park.","are",
  "many trees 是复数，be 用 are。","复数用 are。",1,"句式·句型"),
 choice(27,5,"— I don't like coffee. — ____.",
  ["A. So do I","B. Neither do I","C. Neither I do","D. So don't I"],
  "B","“我也不”用 Neither + 助动词 + 主语：Neither do I。","Neither + 助动词 + 主语。",1,"句式·句型"),
]
# T28 祈使/感叹/使役
NEW += [
 choice(28,1,"____ beautiful the flowers are!",
  ["A. What","B. How","C. What a","D. How a"],
  "B","How + 形容词 + 主语+谓语！","感叹句 How + 形容词。",1,"句式·特殊"),
 choice(28,2,"I had my watch ____ yesterday.",
  ["A. repair","B. to repair","C. repaired","D. repairing"],
  "C","have sth done：让别人修手表，用过去分词。","have sth done。",1,"句式·特殊"),
 choice(28,3,"The teacher made the students ____ the classroom.",
  ["A. clean","B. to clean","C. cleaning","D. cleaned"],
  "A","make sb do：后接不带 to 的原形。","make sb do 原形。",1,"句式·特殊"),
 fill(28,4,"____ (What/How) a lovely day it is!","What",
  "What + a/an + 形容词 + 名词！","感叹句 What + 名词。",1,"句式·特殊"),
 choice(28,5,"He was made ____ overtime last night.",
  ["A. work","B. to work","C. working","D. worked"],
  "B","使役动词被动语态要加 to：was made to work。","被动加 to。",2,"句式·特殊"),
]

existing.update((e["tutorial_id"], e["no"]) for e in NEW)
exs.extend(NEW)
exs.sort(key=lambda e: (e["tutorial_id"], e["no"]))
data["exercises"] = exs
P.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
from collections import Counter
cnt = Counter(e["tutorial_id"] for e in exs)
print("exercises total:", len(exs))
print("per tutorial:", dict(sorted(cnt.items())))

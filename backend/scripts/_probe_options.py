# -*- coding: utf-8 -*-
import json, io, sys, re
sys.stdout.reconfigure(encoding="utf-8")
d = json.load(io.open(r"app\data\grammar_tutorials.json", encoding="utf-8"))

HINT_OPT = re.compile(r"可选[:：]\s*(.+)")
SPLIT = re.compile(r"[／/、,，]+")
LEAD = re.compile(r"^(填|用|选|动词原形|可|应)\s*")
NONE = "（不填）"

PRON = {
 "I":["I","me","my","mine","myself"],"me":["I","me","my","mine","myself"],
 "my":["I","me","my","mine","myself"],"mine":["I","me","my","mine","myself"],"myself":["I","me","my","mine","myself"],
 "he":["he","him","his","himself"],"him":["he","him","his","himself"],"his":["he","him","his","himself"],"himself":["he","him","his","himself"],
 "she":["she","her","hers","herself"],"her":["she","her","hers","herself"],"hers":["she","her","hers","herself"],"herself":["she","her","hers","herself"],
 "they":["they","them","their","theirs","themselves"],"them":["they","them","their","theirs","themselves"],
 "their":["they","them","their","theirs","themselves"],"theirs":["they","them","their","theirs","themselves"],"themselves":["they","them","their","theirs","themselves"],
 "we":["we","us","our","ours","ourselves"],"us":["we","us","our","ours","ourselves"],
 "our":["we","us","our","ours","ourselves"],"ours":["we","us","our","ours","ourselves"],"ourselves":["we","us","our","ours","ourselves"],
 "it":["it","its","itself"],"its":["it","its","itself"],"itself":["it","its","itself"],
 "you":["you","your","yours","yourself"],"your":["you","your","yours","yourself"],
 "yours":["you","your","yours","yourself"],"yourself":["you","your","yours","yourself"],
}
WH = ["who","whom","whose","what","which","when","where","why","how"]
CONJ = {
 "although":["although","though","even though","but"],
 "though":["although","though","even though","but"],
 "because":["because","since","as","for"],
 "since":["because","since","as","for"],
 "until":["until","when","before","while"],
 "when":["when","while","before","until"],
 "while":["when","while","before","until"],
 "before":["before","after","until","when"],
 "after":["before","after","until","when"],
 "if":["if","whether","unless","though"],
 "whether":["if","whether","unless","though"],
 "unless":["unless","if","whether","though"],
 "than":["than","that","then","as"],
 "that":["that","which","who","than"],
}
PREP = {
 "in":["in","on","at","into"],"on":["on","in","at","onto"],
 "at":["at","in","on","to"],"of":["of","for","from","to"],
 "for":["for","of","to","from"],"to":["to","for","of","with"],
 "with":["with","by","for","of"],"by":["by","with","from","for"],
 "from":["from","of","for","by"],"about":["about","of","on","for"],
}
QUANT = {
 "some":["some","any","no"],"any":["some","any","no"],"no":["some","any","no"],
 "either":["both","either","neither","none"],"neither":["both","either","neither","none"],
 "both":["both","either","neither","none"],"none":["both","either","neither","none"],
 "something":["something","anything","nothing","everything"],"anything":["something","anything","nothing","everything"],
 "nothing":["something","anything","nothing","everything"],"everything":["something","anything","nothing","everything"],
 "someone":["someone","anyone","no one","everyone"],"anyone":["someone","anyone","no one","everyone"],
 "nobody":["somebody","anybody","nobody","everybody"],"somebody":["somebody","anybody","nobody","everybody"],
 "everybody":["somebody","anybody","nobody","everybody"],"anybody":["somebody","anybody","nobody","everybody"],
 "much":["much","many","more","most"],"many":["much","many","more","most"],
 "more":["much","many","more","most"],"most":["much","many","more","most"],
 "other":["other","others","the other","the others","another"],
 "others":["other","others","the other","the others","another"],
 "another":["other","others","the other","the others","another"],
}
IRREG = {
 "mouse":["mouse","mice","mouses","mices"],"mice":["mouse","mice","mouses","mices"],
 "foot":["foot","feet","foots"],"feet":["foot","feet","foots"],
 "tooth":["tooth","teeth","tooths"],"teeth":["tooth","teeth","tooths"],
 "child":["child","children","childs"],"children":["child","children","childs"],
 "man":["man","men","mans"],"men":["man","men","mans"],
 "woman":["woman","women","womans"],"women":["woman","women","womans"],
 "person":["person","people","persons"],"people":["person","people","persons"],
 "sheep":["sheep","sheeps"],"deer":["deer","deers"],"fish":["fish","fishes"],
 "go":["go","goes","went","gone","going"],"gone":["go","goes","went","gone","going"],"going":["go","goes","went","gone","going"],
 "get":["get","gets","got","gotten","getting"],
 "have":["have","has","had","having"],"has":["have","has","had","having"],"had":["have","has","had","having"],"having":["have","has","had","having"],
 "be":["be","is","am","are","was","were","been","being"],"been":["be","is","am","are","was","were","been","being"],
 "is":["is","am","are","was","were","be","been"],"am":["is","am","are","was","were","be","been"],
 "are":["is","am","are","was","were","be","been"],"was":["is","am","are","was","were","be","been"],
 "were":["is","am","are","was","were","be","been"],"being":["is","am","are","was","were","be","been"],
 "speak":["speak","speaks","spoke","spoken","speaking"],
 "keep":["keep","keeps","kept","keeping"],"kept":["keep","keeps","kept","keeping"],
 "build":["build","builds","built","building"],"built":["build","builds","built","building"],
 "borrow":["borrow","borrows","borrowed","borrowing"],
 "cry":["cry","cries","cried","crying"],"cries":["cry","cries","cried","crying"],
}
PHRASE = {
 "much more":["much more","many more","more much","much most"],
 "thousands of":["thousands of","thousand of","thousands","three thousand"],
 "a number of":["a number of","the number of","number of","the numbers of"],
 "the number of":["the number of","a number of","number of","the numbers of"],
}
ART = {"a","an","the"}
for w in list(ART):
    QUANT[w] = ["a","an","the",NONE]

def inflect(w):
    w = w.strip()
    lo = w.lower()
    if lo in PRON: return PRON[lo]
    if lo in WH: return WH
    if lo in CONJ: return CONJ[lo]
    if lo in PREP: return PREP[lo]
    if lo in QUANT: return QUANT[lo]
    if lo in IRREG: return IRREG[lo]
    if lo in PHRASE: return PHRASE[lo]
    if w.endswith("'"):
        base = w[:-1]
        stem = base[:-1] if base.endswith("s") else base
        return [w, base, stem+"'s", stem]
    if "-" in w:
        a, b = w.split("-", 1)
        if b == "by":
            return [w, a+"s-"+b, a+"-"+b+"s", a+"s-"+b+"s"]
        out = [w]
        for x in [a, a+"s"]:
            for y in [b, b+"s"]:
                if x+"-"+y not in out: out.append(x+"-"+y)
        return out[:6]
    out = {w}
    if not re.match(r"^[a-z]+$", lo): return list(out)
    if lo.endswith("ily"):
        stem = w[:-3]
        return [w, stem, stem+"y", stem+"iness"]
    if lo.endswith("ly"):
        stem = w[:-2]
        out.add(stem)
        if stem.endswith("ful"):
            out.add(stem[:-4] + "e"); out.add(stem + "ness")
        else:
            out.add(stem + "ness")
        return list(out)
    if lo.endswith("y"):
        stem = w[:-1]
        out |= {stem+"ier", stem+"iest", stem+"ies", stem+"iness"}
        return list(out)
    if lo.endswith("ing") and len(w) > 5:
        stem = w[:-3]
        out |= {stem, stem+"s", "to "+stem}
        return list(out)
    if lo.endswith("ed") and len(w) > 3:
        stem = w[:-1] if w[-2] in "bcdfghjklmnpqrstvwxz" and w[-3] not in "aeiou" else w[:-1]
        # 常见：lived->live, finished->finish
        stem = w[:-1]
        out |= {stem, stem+"s", "to "+stem}
        return list(out)
    if lo.endswith("er") and len(w) > 4:
        out |= {w[:-2], w[:-2]+"est"}
    if lo.endswith("est") and len(w) > 4:
        out |= {w[:-3], w[:-3]+"er"}
    if lo.endswith("s") and len(w) > 3 and re.match(r"^[a-z]+s$", lo):
        out.add(w[:-1])
    if lo.endswith(("s","x","ch","sh","o")): out.add(w+"es")
    else: out.add(w+"s")
    if lo.endswith("e"): out.add(w+"d"); out.add(w[:-1]+"ing")
    else: out.add(w+"ed"); out.add(w+"ing")
    out.add("to "+w)
    if not lo.endswith("ful"): out.add(w+"ful")
    if not lo.endswith("ness"): out.add(w+"ness")
    return list(out)

def hint_candidates(hint):
    if not hint: return []
    m = HINT_OPT.search(hint)
    if not m: return []
    seg = LEAD.sub("", m.group(1).strip())
    parts = [p.strip() for p in SPLIT.split(seg) if p.strip()]
    return [p for p in parts if re.search(r"[a-zA-Z]", p) or p == NONE]

def _has(pool, x):
    lx = x.lower()
    return any(p.lower() == lx for p in pool)

def options_for(ans, hint):
    ans = ans.strip()
    ans_low = ans.lower()
    cands = [c for c in hint_candidates(hint) if c.lower() != ans_low]
    pool = [ans]
    for c in cands:
        if not _has(pool, c): pool.append(c)
    if ans_low in PHRASE:
        for x in PHRASE[ans_low]:
            if not _has(pool, x): pool.append(x)
    if ";" in ans:
        parts = [p.strip() for p in ans.split(";") if p.strip()]
        if len(parts) == 2:
            p1, p2 = parts
            for x in [p2+"; "+p1, p1+"; "+p1, p2+"; "+p2]:
                if not _has(pool, x): pool.append(x)
    toks = ans.split()
    if len(toks) >= 2 and ";" not in ans:
        if toks[-1].lower() in ("we","they") and toks[0].lower() in ("shall","will","would","can","could","do","does","did","are","is","am","was","were"):
            for m in ["will","do","are","can"]:
                s = m + " " + toks[-1]
                if not _has(pool, s): pool.append(s)
        else:
            for i in range(len(toks)):
                fam = [v for v in inflect(toks[i]) if v.lower() != toks[i].lower()]
                for v in fam:
                    alt = toks.copy(); alt[i] = v
                    s = " ".join(alt)
                    if not _has(pool, s): pool.append(s)
                    if len(pool) >= 6: break
                if len(pool) >= 6: break
    else:
        fam = inflect(toks[-1]) if len(toks) == 1 else []
        for v in fam:
            s = v if len(toks) == 1 else " ".join(toks[:-1]+[v])
            if not _has(pool, s): pool.append(s)
    for g in ["____", "——"]:
        if len(pool) >= 4: break
        if not _has(pool, g): pool.append(g)
    return pool[:4]

total = 0; short = 0
for t in d["tutorials"]:
    teach = t.get("teach")
    if not teach: continue
    for m in teach.get("micro", []):
        fl = m.get("follow")
        if not fl or not fl.get("q"): continue
        total += 1
        opts = options_for(fl.get("answer",""), fl.get("hint",""))
        if len(opts) < 4:
            short += 1
            print("SHORT", repr(fl.get("answer")), "->", opts, "| hint:", repr(fl.get("hint")))
        if len(opts) < 2 or len(opts) != len(set(p.lower() for p in opts)):
            print("BAD", repr(fl.get("answer")), "->", opts, "| hint:", repr(fl.get("hint")))
print("total", total, "short(<4):", short)

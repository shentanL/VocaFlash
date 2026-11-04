# -*- coding: utf-8 -*-
import json, io, sys, re
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"app")
from core.tutorial import _follow_options, _OPT_PRON, _OPT_CONJ, _OPT_PREP, _OPT_QUANT, _OPT_WH, _OPT_IRREG, _OPT_NONE

PRON_BRIEF = {
 "I":"主格·做主语","me":"宾格·做宾语/介词后","my":"形容词性物主·后接名词","mine":"名词性物主·独立使用","myself":"反身·动作回到主语",
 "he":"主格·做主语","him":"宾格·做宾语/介词后","his":"物主·后接名词或独立","himself":"反身·动作回到主语",
 "she":"主格·做主语","her":"宾格·做宾语/介词后；也作物主","hers":"名词性物主·独立使用","herself":"反身·动作回到主语",
 "they":"主格·做主语","them":"宾格·做宾语/介词后","their":"形容词性物主·后接名词","theirs":"名词性物主·独立使用","themselves":"反身·动作回到主语",
 "we":"主格·做主语","us":"宾格·做宾语/介词后","our":"形容词性物主·后接名词","ours":"名词性物主·独立使用","ourselves":"反身·动作回到主语",
 "you":"主/宾格","your":"物主·后接名词","yours":"名词性物主·独立使用","yourself":"反身·动作回到主语",
 "it":"主/宾格","its":"物主·后接名词","itself":"反身·动作回到主语",
}
ART_BRIEF = {"a":"不定冠词·泛指一个","an":"不定冠词·后接元音开头的词","the":"定冠词·特指", _OPT_NONE:"不填·零冠词"}
CONJ_BRIEF = {
 "although":"虽然·表让步","though":"虽然·表让步","even though":"即使·表让步","but":"但是·表转折",
 "because":"因为·表原因","since":"因为/自从","as":"因为/当/作为","for":"因为(并列句,较正式)",
 "until":"直到…才","when":"当…时","before":"在…之前","while":"当…时/然而",
 "after":"在…之后","if":"如果·表条件","whether":"是否","unless":"除非",
 "than":"比·比较级后","that":"那个/引导从句","then":"然后","which":"哪一个/引导从句","who":"谁·做主语",
}
PREP_BRIEF = {
 "in":"在…里/内(大时间大地点)","on":"在…上/具体某天","at":"在…点/小地点","into":"进入…里面",
 "of":"…的(所属)","for":"为了/给/持续","from":"从…来","to":"到…/朝…","with":"和…一起/用","by":"被/通过/在…旁",
 "about":"关于/大约",
}
QUANT_BRIEF = {
 "some":"一些·用于肯定句/请求","any":"一些·用于否定/疑问","no":"没有·否定","none":"(三者以上)都不",
 "both":"两者都","either":"两者中任一","neither":"两者都不",
 "something":"某事(肯定)","anything":"任何事(否定/疑问)","nothing":"没有什么","everything":"一切",
 "someone":"某人(肯定)","anyone":"任何人(否定/疑问)","no one":"没有人","everyone":"每个人",
 "somebody":"某人(肯定)","anybody":"任何人(否定/疑问)","nobody":"没有人","everybody":"每个人",
 "much":"多·修饰不可数","many":"多·修饰可数","more":"更多","most":"最多/大多数",
 "other":"另一个/其他","others":"其他人/物","the other":"(两者中)另一个","the others":"其余那些","another":"再一个/另一个",
 "a":"不定冠词·泛指一个","an":"不定冠词·后接元音","the":"定冠词·特指", _OPT_NONE:"不填·零冠词",
}
WH_BRIEF = {"who":"谁(做主语)","whom":"谁(做宾语)","whose":"谁的","what":"什么","which":"哪一个","when":"什么时候","where":"哪里","why":"为什么","how":"怎样"}
NOUN_SUFFIX = ("ness","tion","sion","ment","ity","er","or","ist","ship","hood","ance","ence")
ADJ_SUFFIX = ("ful","ous","ive","able","ible","al","ic","y")
ADV_SUFFIX = ("ly",)
IRREG_BRIEF = {
 "go":"动词 go 的原形","goes":"go 的三单","went":"go 的过去式","gone":"go 的过去分词","going":"go 的现在分词",
 "get":"动词 get 的原形","gets":"get 的三单","got":"get 的过去式","gotten":"get 的过去分词","getting":"get 的现在分词",
 "have":"动词 have 的原形","has":"have 的三单","had":"have 的过去式/过去分词","having":"have 的现在分词",
 "be":"动词 be 的原形","is":"be 的三单(现在)","am":"be 的第一人称(现在)","are":"be 的复数(现在)","was":"be 的过去(单)","were":"be 的过去(复)","been":"be 的过去分词","being":"be 的现在分词",
 "speak":"动词 speak 的原形","speaks":"speak 的三单","spoke":"speak 的过去式","spoken":"speak 的过去分词","speaking":"speak 的现在分词",
 "keep":"动词 keep 的原形","keeps":"keep 的三单","kept":"keep 的过去式/过去分词","keeping":"keep 的现在分词",
 "build":"动词 build 的原形","builds":"build 的三单","built":"build 的过去式/过去分词","building":"build 的现在分词",
 "borrow":"动词 borrow 的原形","borrows":"borrow 的三单","borrowed":"borrow 的过去式/过去分词","borrowing":"borrow 的现在分词",
 "cry":"动词 cry 的原形","cries":"cry 的三单","cried":"cry 的过去式/过去分词","crying":"cry 的现在分词",
 "mouse":"老鼠(单数)","mice":"老鼠(复数)","foot":"脚(单数)","feet":"脚(复数)","tooth":"牙(单数)","teeth":"牙(复数)",
 "child":"孩子(单数)","children":"孩子(复数)","man":"男人(单数)","men":"男人(复数)","woman":"女人(单数)","women":"女人(复数)",
 "person":"人(单数)","people":"人们(复数)","sheep":"羊(单复同形)","deer":"鹿(单复同形)","fish":"鱼(单复同形)",
}

def brief(w):
    w = w.strip(); lo = w.lower()
    if w in ("____","——"): return "空（不填）"
    if lo in PRON_BRIEF: return PRON_BRIEF[lo]
    if lo in ART_BRIEF: return ART_BRIEF[lo]
    if lo in CONJ_BRIEF: return CONJ_BRIEF[lo]
    if lo in PREP_BRIEF: return PREP_BRIEF[lo]
    if lo in QUANT_BRIEF: return QUANT_BRIEF[lo]
    if lo in WH_BRIEF: return WH_BRIEF[lo]
    if lo in IRREG_BRIEF: return IRREG_BRIEF[lo]
    # 短语特例
    if lo == "the number of": return "……的数量(谓语用单数 is)"
    if lo == "a number of": return "许多(谓语用复数 are)"
    if lo == "number of": return "……的数量(少了 the)"
    if lo == "the numbers of": return "……的数量(数量不加复数)"
    if lo == "thousands of": return "数千·成千上万(固定短语)"
    if lo == "thousand of": return "千的(错误搭配,缺 s)"
    if lo == "three thousand": return "三千(具体数字后不加 s)"
    if lo == "much more": return "多得多(修饰不可数比较级)"
    if lo == "many more": return "多得多(修饰可数比较级)"
    if lo == "more much": return "语序错误"
    if lo == "much most": return "语序错误"
    if lo == "shall we": return "shall 提议·反意问(Let's…, shall we?)"
    if lo.startswith("to "): return "不定式( to + 动词原形 )"
    if lo.endswith("ness"): return "名词(…ness 抽象名词)"
    if lo.endswith("tion") or lo.endswith("sion") or lo.endswith("ment") or lo.endswith("ity"): return "名词"
    if lo.endswith("er") or lo.endswith("or") or lo.endswith("ist"): return "名词(表人或物)"
    if lo.endswith("ing"): return "现在分词/动名词(进行时、介词后、做名词)"
    if lo.endswith("ed"): return "过去式/过去分词(一般过去时、完成/被动)"
    if lo.endswith("est"): return "最高级(三者以上)"
    if lo.endswith("er") and len(lo) > 3: return "比较级(两者比较)"
    if lo.endswith("ly") and len(lo) > 4: return "副词·修饰动词/形容词/句子"
    if lo.endswith(("ful","ous","ive","able","ible","al","ic")): return "形容词·修饰名词"
    if re.match(r"^[a-z]+y$", lo) and len(lo) > 3: return "形容词·修饰名词"
    if re.match(r"^[a-z]+s$", lo): return "名词复数或动词三单"
    return ""

def tag_for(ans, opt):
    a, o = ans.strip().lower(), opt.strip().lower()
    if a == o: return ""
    if ";" in ans and ";" in opt and a != o: return "词序混用"
    if a in _OPT_PRON or o in _OPT_PRON: return "代词格混用"
    if a in _OPT_CONJ or o in _OPT_CONJ: return "连词混淆"
    if a in _OPT_PREP or o in _OPT_PREP: return "介词混用"
    if a in _OPT_WH or o in _OPT_WH: return "疑问词混淆"
    if a in _OPT_QUANT or o in _OPT_QUANT: return "限定词混用"
    if a in ("a","an","the") or o in ("a","an","the") or _OPT_NONE.lower() in (a,o): return "冠词混淆"
    if a in _OPT_IRREG or o in _OPT_IRREG: return "动词形式混用"
    if a.rstrip("s") == o.rstrip("s") or o + "s" == a or a + "s" == o: return "单复数混用"
    if a.endswith("er") or a.endswith("est") or o.endswith("er") or o.endswith("est"): return "比较级/最高级混用"
    tails = ("ly","ful","ness","ing","ed","er","est","ive","ous","able")
    if any((a.endswith(t)) != (o.endswith(t)) for t in tails): return "词性混用"
    return "易混词混淆"

def why_wrong(ans, opt):
    a, o = ans.strip(), opt.strip()
    if a.lower() == o.lower(): return ""
    tag = tag_for(a, o)
    if tag == "词序混用":
        return "顺序不能调换：这里固定是「" + a + "」"
    ab = brief(a); ob = brief(o)
    if ab and ob and tag != "词序混用":
        return "这里要用 " + a + "（" + ab + "）；" + o + " 是" + ob + "，用在这里不对"
    return "这里正确答案是 " + a + "，别选 " + o

d = json.load(io.open(r"app\data\grammar_tutorials.json", encoding="utf-8"))
total = 0; fallback = 0; shown = 0; tags = {}
for t in d["tutorials"]:
    teach = t.get("teach") or {}
    for m in teach.get("micro", []):
        fl = m.get("follow")
        if not fl or not fl.get("q"): continue
        total += 1
        ans = fl.get("answer","")
        opts = list((_follow_options(ans, fl.get("hint","")) or {}).values())
        for opt in opts:
            if opt == ans: continue
            tag = tag_for(ans, opt); tags[tag] = tags.get(tag, 0) + 1
            ww = why_wrong(ans, opt)
            if ww.startswith("这里正确答案是"):
                fallback += 1
            if shown < 40:
                shown += 1
                print(f"[{tag}] ans={ans!r} opt={opt!r} -> {ww}")
print("\ntotal follows:", total, "| fallback count:", fallback)
print("tags:", tags)

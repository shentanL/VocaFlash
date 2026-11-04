# -*- coding: utf-8 -*-
"""在 tutorial.py 追加误概念标签/错因生成，并改 follow 输出"""
import io

P = r"app\core\tutorial.py"
src = io.open(P, encoding="utf-8").read()

META = r'''

# ---------- 误概念标签 + 选项错因（阶段二/三：确定性诊断基础） ----------
_OPT_BRIEF_PRON = {
 "I":"主格·做主语","me":"宾格·做宾语/介词后","my":"形容词性物主·后接名词","mine":"名词性物主·独立使用","myself":"反身·动作回到主语",
 "he":"主格·做主语","him":"宾格·做宾语/介词后","his":"物主·后接名词或独立","himself":"反身·动作回到主语",
 "she":"主格·做主语","her":"宾格·做宾语/介词后；也作物主","hers":"名词性物主·独立使用","herself":"反身·动作回到主语",
 "they":"主格·做主语","them":"宾格·做宾语/介词后","their":"形容词性物主·后接名词","theirs":"名词性物主·独立使用","themselves":"反身·动作回到主语",
 "we":"主格·做主语","us":"宾格·做宾语/介词后","our":"形容词性物主·后接名词","ours":"名词性物主·独立使用","ourselves":"反身·动作回到主语",
 "you":"主/宾格","your":"物主·后接名词","yours":"名词性物主·独立使用","yourself":"反身·动作回到主语",
 "it":"主/宾格","its":"物主·后接名词","itself":"反身·动作回到主语",
}
_OPT_BRIEF_CONJ = {
 "although":"虽然·表让步","though":"虽然·表让步","even though":"即使·表让步","but":"但是·表转折",
 "because":"因为·表原因","since":"因为/自从","as":"因为/当/作为","for":"因为(并列句,较正式)",
 "until":"直到…才","when":"当…时","before":"在…之前","while":"当…时/然而",
 "after":"在…之后","if":"如果·表条件","whether":"是否","unless":"除非",
 "than":"比·比较级后","that":"那个/引导从句","then":"然后","which":"哪一个/引导从句","who":"谁·做主语",
 "now that":"既然·表原因","so":"所以·表结果",
}
_OPT_BRIEF_PREP = {
 "in":"在…里/内(大时间大地点)","on":"在…上/具体某天","at":"在…点/小地点","into":"进入…里面",
 "of":"…的(所属)","for":"为了/给/持续","from":"从…来","to":"到…/朝…","with":"和…一起/用","by":"被/通过/在…旁",
 "about":"关于/大约",
}
_OPT_BRIEF_QUANT = {
 "some":"一些·用于肯定句/请求","any":"一些·用于否定/疑问","no":"没有·否定","none":"(三者以上)都不",
 "both":"两者都","either":"两者中任一","neither":"两者都不",
 "something":"某事(肯定)","anything":"任何事(否定/疑问)","nothing":"没有什么","everything":"一切",
 "someone":"某人(肯定)","anyone":"任何人(否定/疑问)","no one":"没有人","everyone":"每个人",
 "somebody":"某人(肯定)","anybody":"任何人(否定/疑问)","nobody":"没有人","everybody":"每个人",
 "much":"多·修饰不可数","many":"多·修饰可数","more":"更多","most":"最多/大多数",
 "other":"另一个/其他","others":"其他人/物","the other":"(两者中)另一个","the others":"其余那些","another":"再一个/另一个",
 "a":"不定冠词·泛指一个","an":"不定冠词·后接元音开头的词","the":"定冠词·特指", _OPT_NONE:"不填·零冠词",
}
_OPT_BRIEF_WH = {"who":"谁(做主语)","whom":"谁(做宾语)","whose":"谁的","what":"什么","which":"哪一个","when":"什么时候","where":"哪里","why":"为什么","how":"怎样"}
_OPT_BRIEF_IRREG = {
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
_OPT_BRIEF_WORDS = {
 "good":"形容词·好的","well":"副词·好地/健康","luck":"名词·运气","lucky":"形容词·幸运的","luckily":"副词·幸运地","luckiness":"名词·幸运",
 "care":"名词/动词·关心","careful":"形容词·小心的","carefully":"副词·小心地","carefulness":"名词·小心",
 "shoe":"名词·鞋(单数)","shoes":"名词·鞋(复数)","bus":"名词·公共汽车(泛指)","a bus":"一辆公共汽车(单数可数)",
 "fast":"快(原级,形容词/副词)","faster":"更快(比较级)","fastest":"最快(最高级)","hard":"努力/硬(原级)","harder":"更努力(比较级)","hardest":"最努力(最高级)",
 "old":"老/旧(原级)","older":"更老(比较级·两者)","oldest":"最老(最高级·三者以上)","heavy":"重(形容词)","heavier":"更重(比较级)","heaviest":"最重(最高级)",
 "minute":"分钟(单数)","minutes":"分钟(复数)","minute's":"分钟的(单数所有格)","minutes'":"分钟的(复数所有格)",
 "clean":"打扫(动词原形)","cleans":"打扫(三单)","cleaned":"打扫(过去式)","cleaning":"打扫(现在分词/动名词)",
 "help":"帮助(动词原形)","helps":"帮助(三单)","helped":"帮助(过去式)","helping":"帮助(现在分词)",
 "live":"居住/生活(动词原形)","lives":"居住(三单)/生命(复数)","lived":"居住(过去式)","living":"居住(现在分词)",
 "visit":"拜访(动词原形)","visits":"拜访(三单)","visited":"拜访(过去式)","visiting":"拜访(现在分词)",
 "walk":"走路(动词原形)","walks":"走路(三单)","walked":"走路(过去式)","walking":"走路(现在分词)",
 "wait":"等待(动词原形)","waits":"等待(三单)","waited":"等待(过去式)","waiting":"等待(现在分词)",
 "work":"工作(动词原形/名词)","works":"工作(三单/复数)","worked":"工作(过去式)","working":"工作(现在分词)",
 "knock":"敲(动词原形)","knocks":"敲(三单)","knocked":"敲(过去式)","knocking":"敲(现在分词)",
 "finish":"完成(动词原形)","finishes":"完成(三单)","finished":"完成(过去式)","finishing":"完成(现在分词)",
 "read":"读(原形)","reads":"读(三单)","reading":"读(现在分词/动名词)",
 "look":"看(动词原形)","looks":"看(三单)","looked":"看(过去式)","looking":"看(现在分词)",
 "the number of":"……的数量(谓语用单数 is)","a number of":"许多(谓语用复数 are)","number of":"……的数量(缺 the)","the numbers of":"……的数量(不可加复数)",
 "thousands of":"数千·成千上万(固定短语)","thousand of":"千的(错误搭配,缺 s)","three thousand":"三千(具体数字后不加 s)",
 "much more":"多得多(修饰不可数)","many more":"多得多(修饰可数)","more much":"语序错误","much most":"语序错误",
 "shall we":"shall 提议·反意问(Let's…, shall we?)","don't":"don't 否定(助动词+not)","no":"不(直接否定名词/回答)","so":"所以·表结果","neither":"两者都不/也不",
 "now that":"既然·表原因","unless":"除非·表条件",
}


def _opt_brief(w: str) -> str:
    """选项/答案的功能简述（用于错因文案）。"""
    w = w.strip()
    lo = w.lower()
    if w in ("____", "——"):
        return "空（不填）"
    if lo in _OPT_BRIEF_PRON: return _OPT_BRIEF_PRON[lo]
    if lo in _OPT_BRIEF_QUANT: return _OPT_BRIEF_QUANT[lo]
    if lo in _OPT_BRIEF_CONJ: return _OPT_BRIEF_CONJ[lo]
    if lo in _OPT_BRIEF_PREP: return _OPT_BRIEF_PREP[lo]
    if lo in _OPT_BRIEF_WH: return _OPT_BRIEF_WH[lo]
    if lo in _OPT_BRIEF_IRREG: return _OPT_BRIEF_IRREG[lo]
    if lo in _OPT_BRIEF_WORDS: return _OPT_BRIEF_WORDS[lo]
    if lo.startswith("to "): return "不定式( to + 动词原形 )"
    if lo.endswith("ness"): return "名词(…ness 抽象名词)"
    if lo.endswith(("tion","sion","ment","ity")): return "名词"
    if lo.endswith(("er","or","ist")) and len(lo) > 3: return "名词(表人或物)"
    if lo.endswith("ing"): return "现在分词/动名词(进行时、介词后、做名词)"
    if lo.endswith("ed"): return "过去式/过去分词(一般过去时、完成/被动)"
    if lo.endswith("est"): return "最高级(三者以上)"
    if lo.endswith("er") and len(lo) > 3: return "比较级(两者比较)"
    if lo.endswith("ly") and len(lo) > 4: return "副词·修饰动词/形容词/句子"
    if lo.endswith(("ful","ous","ive","able","ible","al","ic")): return "形容词·修饰名词"
    if re.match(r"^[a-z]+y$", lo) and len(lo) > 3: return "形容词·修饰名词"
    if re.match(r"^[a-z]+s$", lo): return "名词复数或动词三单"
    return ""


_OPT_TAG_SUFFIX = ("ly", "ful", "ness", "ing", "ed", "er", "est", "ive", "ous", "able")


def _opt_tag(ans: str, opt: str) -> str:
    """误概念标签：opt 相对 ans 错在哪一类。"""
    a, o = ans.strip().lower(), opt.strip().lower()
    if a == o: return ""
    if ";" in ans and ";" in opt and a != o: return "词序混用"
    if a in _OPT_PRON or o in _OPT_PRON: return "代词格混用"
    if a in _OPT_CONJ or o in _OPT_CONJ: return "连词混淆"
    if a in _OPT_PREP or o in _OPT_PREP: return "介词混用"
    if a in _OPT_WH or o in _OPT_WH: return "疑问词混淆"
    if a in _OPT_QUANT or o in _OPT_QUANT: return "限定词混用"
    if a in ("a", "an", "the") or o in ("a", "an", "the") or _OPT_NONE.lower() in (a, o): return "冠词混淆"
    if a in _OPT_IRREG or o in _OPT_IRREG: return "动词形式混用"
    if a.rstrip("s") == o.rstrip("s") or o + "s" == a or a + "s" == o: return "单复数混用"
    if a.endswith(("er", "est")) or o.endswith(("er", "est")): return "比较级/最高级混用"
    if any(a.endswith(t) != o.endswith(t) for t in _OPT_TAG_SUFFIX): return "词性混用"
    return "易混词混淆"


def _opt_why(ans: str, opt: str) -> str:
    """选项错因文案：为什么不该选 opt。"""
    a, o = ans.strip(), opt.strip()
    if a.lower() == o.lower(): return ""
    tag = _opt_tag(a, o)
    if tag == "词序混用":
        return "顺序不能调换：这里固定是「" + a + "」"
    ab, ob = _opt_brief(a), _opt_brief(o)
    if ab and ob:
        return "这里要用 " + a + "（" + ab + "）；" + o + " 是" + ob + "，用在这里不对"
    if ob:
        return "这里要用 " + a + "（" + ab + "）；" + o + " 是" + ob + "，不满足题目要求"
    return "这里正确答案是 " + a + "，" + o + " 不是本题的正确形式"


def _follow_build(answer: str, hint: str) -> dict:
    """生成 4 选 1：options + 每选项误概念标签/错因 meta。"""
    opts = _follow_options(answer, hint)
    if not opts:
        return {"options": {}, "meta": {}}
    meta = {}
    for k, v in opts.items():
        if v.strip().lower() == (answer or "").strip().lower():
            meta[k] = {"tag": "", "why": ""}
        else:
            meta[k] = {"tag": _opt_tag(answer, v), "why": _opt_why(answer, v)}
    return {"options": opts, "meta": meta}


'''

OLD = '''        fl = m.get("follow")
        if fl and (fl.get("q")):
            cards.append({"type": "follow", "q": fl.get("q", ""),
                          "options": _follow_options(fl.get("answer", ""), fl.get("hint", "")),
                          "answer": fl.get("answer", ""),
                          "why": fl.get("why", ""),
                          "hint": fl.get("hint", ""),
                          "fill": False})'''

NEW = '''        fl = m.get("follow")
        if fl and (fl.get("q")):
            fb = _follow_build(fl.get("answer", ""), fl.get("hint", ""))
            cards.append({"type": "follow", "q": fl.get("q", ""),
                          "options": fb["options"],
                          "meta": fb["meta"],
                          "answer": fl.get("answer", ""),
                          "why": fl.get("why", ""),
                          "hint": fl.get("hint", ""),
                          "fill": False})'''

anchor = "def _follow_options(answer: str, hint: str) -> dict[str, str]:"
assert anchor in src, "anchor missing"
assert OLD in src, "old follow block missing"
src = src.replace(OLD, NEW, 1)
src = src.replace(anchor, META + "\n\n" + anchor, 1)
io.open(P, "w", encoding="utf-8", newline="\n").write(src)
print("patched tutorial.py")

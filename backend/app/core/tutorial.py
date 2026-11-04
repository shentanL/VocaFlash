# -*- coding: utf-8 -*-
"""教程结构化引擎：长篇语法教程 → ADHD 友好的知识点卡片流。

借鉴 hzpt-inet-club/english-note（5.5k★，"把复杂语法掰碎了讲"）思路：
长文本拆成小卡片（节标题/例句/讲解），例句英中对照 + 可发音。

卡片类型:
  section  —— 编号节标题（"1、" "一、" 等）
  example  —— 例句卡（英中对照，可点听 TTS）
  text     —— 讲解段落
"""
import hashlib
import json
import random
import re
from pathlib import Path
from typing import Optional

# 句子成分角色数据(2026-09, AI 离线标注的简单句主干色): en 原文 → [S/V/O/P/Z...] 词级角色
_ROLES_DATA = None


def _roles_map() -> dict:
    global _ROLES_DATA
    if _ROLES_DATA is None:
        try:
            p = Path(__file__).resolve().parent.parent / "data" / "sentence_roles.json"
            _ROLES_DATA = json.loads(p.read_text(encoding="utf-8")).get("roles", {})
        except Exception:
            _ROLES_DATA = {}
    return _ROLES_DATA


def _roles_for(en: str) -> list:
    return _roles_map().get(en) or []

# 节标题模式：数字/中文序号开头
_SECTION = re.compile(r"^(\d{1,2}[、．.．\s]|[一二三四五六七八九十]+[、．.])\s*(.+)$")
# 英文段 / 中文段（用于例句拆分）
_EN_SEG = re.compile(r"[A-Za-z][A-Za-z0-9 ,.'’\-!?()/:;]*")
_CN_SEG = re.compile(r"[\u4e00-\u9fff][\u4e00-\u9fff，。；：、！？·""''（）—…\s]*")


def _is_example(s: str) -> bool:
    """完整例句启发式：英文段 ≥3 词 + 含句末标点（.?!）。
    排除讲解行（英文术语列举如 'come, follow, begin'、'will 表推测'）。"""
    en, cn = _split_en_cn(s)
    if not en or not cn:
        return False
    words = len(en.split())
    return words >= 3 and bool(re.search(r"[.!?]", en))


def build_lesson(content: str) -> list[dict]:
    """教程文本 → 知识点卡片列表。"""
    cards: list[dict] = []
    for raw in content.split("\n"):
        s = raw.strip()
        if not s:
            continue
        m = _SECTION.match(s)
        if m and len(s) < 70 and not _is_example(s):
            cards.append({"type": "section", "title": s, "num": m.group(1).strip()})
            continue
        # 美漫原声例句：形如 【美漫原声】<台词> @@key=xxx&start=..&end=..
        if "【美漫原声】" in s:
            body = s.split("【美漫原声】", 1)[1].strip()
            video = None
            vm = re.search(r"@@key=([^&]+)&start=([\d.]+)&end=([\d.]+)", body)
            if vm:
                video = {"key": vm.group(1), "start": float(vm.group(2)),
                         "end": float(vm.group(3))}
                body = body[:vm.start()].strip()
            cards.append({"type": "example", "en": body, "cn": "美漫原声台词",
                          "full": s, "video": video})
            continue
        if _is_example(s):
            en, cn = _split_en_cn(s)
            cards.append({"type": "example", "en": en or s, "cn": cn or "",
                          "full": s})
            continue
        cards.append({"type": "text", "content": s})
    # 合并连续 text（避免碎片化）
    merged: list[dict] = []
    for c in cards:
        if c["type"] == "text" and merged and merged[-1]["type"] == "text":
            merged[-1]["content"] += "\n" + c["content"]
        else:
            merged.append(c)
    return merged


def build_structured_lesson(item: dict, dyn_data: Optional[dict] = None) -> list[dict]:
    """结构化教程 → ADHD 卡片流。

    新增卡片类型:
      formula   —— 公式（一眼看懂骨架，金色大卡）
      section   —— 小节标题
      rule      —— 规则讲解（短句）
      example   —— 例句卡（en 高亮 hl 部分 + cn + 考点 note）
      pitfall   —— 坑/易错点（红色警示）
      mistake   —— 常见错误对照（wrong → right + 为什么）
      dyn       —— gramviz 动态演示(规则动起来, 全覆盖)
    """
    cards: list[dict] = []
    if item.get("teach"):
        return build_coach_lesson(item, dyn_data)
    if item.get("formula"):
        cards.append({"type": "formula", "text": item["formula"]})
    for si, sec in enumerate(item.get("sections", []), 1):
        cards.append({"type": "section", "title": sec.get("t", ""), "num": f"{si}"})
        if sec.get("rule"):
            cards.append({"type": "rule", "content": sec["rule"]})
        for ex in sec.get("examples", []):
            en = ex.get("en", "")
            cards.append({
                "type": "example",
                "en": en,
                "cn": ex.get("cn", ""),
                "hl": ex.get("hl") or [],
                "note": ex.get("note", ""),
                "roles": _roles_for(en),      # 句子成分色(2026-09): 空=复杂句不上色
            })
    for pit in item.get("pitfalls", []):
        cards.append({"type": "pitfall", "content": pit})
    for mk in item.get("mistakes", []):
        cards.append({"type": "mistake", "wrong": mk.get("wrong", ""),
                      "right": mk.get("right", ""), "why": mk.get("why", "")})
    # CEO 拍板(2026-09): 取消教程内全部题目练习 —— selfcheck 数据保留在 JSON, 但不再生成练习卡
    return cards



# ---------- 跟做选择题：fill 填空 → 4 选 1（干扰项规则生成） ----------
_HINT_OPT = re.compile(r"可选[:\uff1a]\s*(.+)")
_OPT_SPLIT = re.compile(r"[\uff0f/\u3001,\uff0c\uff0c]+")
_OPT_LEAD = re.compile(r"^(填|用|选|动词原形|可|应)\s*")
_OPT_NONE = "\uff08\u4e0d\u586b\uff09"

_OPT_PRON = {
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
_OPT_WH = ["who","whom","whose","what","which","when","where","why","how"]
_OPT_CONJ = {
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
_OPT_PREP = {
 "in":["in","on","at","into"],"on":["on","in","at","onto"],
 "at":["at","in","on","to"],"of":["of","for","from","to"],
 "for":["for","of","to","from"],"to":["to","for","of","with"],
 "with":["with","by","for","of"],"by":["by","with","from","for"],
 "from":["from","of","for","by"],"about":["about","of","on","for"],
}
_OPT_QUANT = {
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
_OPT_IRREG = {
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
_OPT_PHRASE = {
 "much more":["much more","many more","more much","much most"],
 "thousands of":["thousands of","thousand of","thousands","three thousand"],
 "a number of":["a number of","the number of","number of","the numbers of"],
 "the number of":["the number of","a number of","number of","the numbers of"],
}
_OPT_ART = {"a","an","the"}
for _w in list(_OPT_ART):
    _OPT_QUANT[_w] = ["a","an","the",_OPT_NONE]


def _opt_inflect(w: str) -> list[str]:
    """单词语形家族：代词/连词/介词/量词/不规则 + 派生规则。"""
    w = w.strip()
    lo = w.lower()
    if lo in _OPT_PRON: return _OPT_PRON[lo]
    if lo in _OPT_WH: return _OPT_WH
    if lo in _OPT_CONJ: return _OPT_CONJ[lo]
    if lo in _OPT_PREP: return _OPT_PREP[lo]
    if lo in _OPT_QUANT: return _OPT_QUANT[lo]
    if lo in _OPT_IRREG: return _OPT_IRREG[lo]
    if lo in _OPT_PHRASE: return _OPT_PHRASE[lo]
    if lo.endswith("n't"):
        base = w[:-3]
        return [w, base, base + " not", "mustn't" if base == "need" else base + "'t"]
    if w.endswith("'"):
        base = w[:-1]
        stem = base[:-1] if base.endswith("s") else base
        return [w, base, stem + "'s", stem]
    if "-" in w:
        a, b = w.split("-", 1)
        if b == "by":
            return [w, a + "s-" + b, a + "-" + b + "s", a + "s-" + b + "s"]
        out = [w]
        for x in [a, a + "s"]:
            for y in [b, b + "s"]:
                if x + "-" + y not in out: out.append(x + "-" + y)
        return out[:6]
    out = {w}
    if not re.match(r"^[a-z]+$", lo):
        return list(out)
    if lo.endswith("ily"):
        stem = w[:-3]
        return [w, stem, stem + "y", stem + "iness"]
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
        out |= {stem + "ier", stem + "iest", stem + "ies", stem + "iness"}
        return list(out)
    if lo.endswith("ing") and len(w) > 5:
        stem = w[:-3]
        out |= {stem, stem + "s", "to " + stem}
        return list(out)
    if lo.endswith("ed") and len(w) > 3:
        stem = w[:-1]
        out |= {stem, stem + "s", "to " + stem}
        return list(out)
    if lo.endswith("er") and len(w) > 4:
        out |= {w[:-2], w[:-2] + "est"}
    if lo.endswith("est") and len(w) > 4:
        out |= {w[:-3], w[:-3] + "er"}
    if lo.endswith("s") and len(w) > 3 and re.match(r"^[a-z]+s$", lo):
        out.add(w[:-1])
    if lo.endswith(("s", "x", "ch", "sh", "o")): out.add(w + "es")
    else: out.add(w + "s")
    if lo.endswith("e"): out.add(w + "d"); out.add(w[:-1] + "ing")
    else: out.add(w + "ed"); out.add(w + "ing")
    out.add("to " + w)
    if not lo.endswith("ful"): out.add(w + "ful")
    if not lo.endswith("ness"): out.add(w + "ness")
    return list(out)


def _opt_hint_candidates(hint: str) -> list[str]:
    """从「可选：A / B」提示里解析候选词。"""
    if not hint:
        return []
    m = _HINT_OPT.search(hint)
    if not m:
        return []
    seg = _OPT_LEAD.sub("", m.group(1).strip())
    parts = [p.strip() for p in _OPT_SPLIT.split(seg) if p.strip()]
    return [p for p in parts if re.search(r"[a-zA-Z]", p) or p == _OPT_NONE]


def _opt_has(pool: list[str], x: str) -> bool:
    lx = x.lower()
    return any(p.lower() == lx for p in pool)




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
    if w in _OPT_BRIEF_PRON or lo in _OPT_BRIEF_PRON: return _OPT_BRIEF_PRON.get(w) or _OPT_BRIEF_PRON[lo]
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
    if (a in _OPT_PRON or a.title() in _OPT_PRON) or (o in _OPT_PRON or o.title() in _OPT_PRON): return "代词格混用"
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




def _follow_options(answer: str, hint: str) -> dict[str, str]:
    """跟做答案 → 4 选 1 选项（A/B/C/D）。答案一定在选项中。"""
    ans = (answer or "").strip()
    ans_low = ans.lower()
    if not ans:
        return {}
    pool = [ans]
    for c in _opt_hint_candidates(hint):
        if c.lower() != ans_low and not _opt_has(pool, c):
            pool.append(c)
    if ans_low in _OPT_PHRASE:
        for x in _OPT_PHRASE[ans_low]:
            if not _opt_has(pool, x):
                pool.append(x)
    if ";" in ans:
        parts = [p.strip() for p in ans.split(";") if p.strip()]
        if len(parts) == 2:
            p1, p2 = parts
            for x in [p2 + "; " + p1, p1 + "; " + p1, p2 + "; " + p2]:
                if not _opt_has(pool, x):
                    pool.append(x)
    toks = ans.split()
    if len(toks) >= 2 and ";" not in ans:
        if toks[-1].lower() in ("we", "they") and toks[0].lower() in ("shall", "will", "would", "can", "could", "do", "does", "did", "are", "is", "am", "was", "were"):
            for m in ["will", "do", "are", "can"]:
                s = m + " " + toks[-1]
                if not _opt_has(pool, s):
                    pool.append(s)
        else:
            for i in range(len(toks)):
                fam = [v for v in _opt_inflect(toks[i]) if v.lower() != toks[i].lower()]
                for v in fam:
                    alt = toks.copy(); alt[i] = v
                    s = " ".join(alt)
                    if _OPT_NONE in s:
                        continue
                    if not _opt_has(pool, s):
                        pool.append(s)
                    if len(pool) >= 6:
                        break
                if len(pool) >= 6:
                    break
    else:
        fam = _opt_inflect(toks[-1]) if len(toks) == 1 else []
        for v in fam:
            s = v if len(toks) == 1 else " ".join(toks[:-1] + [v])
            if not _opt_has(pool, s):
                pool.append(s)
    for g in ["____", "——"]:
        if len(pool) >= 4:
            break
        if not _opt_has(pool, g):
            pool.append(g)
    pool = pool[:4]
    keys = "ABCD"
    return {keys[i]: pool[i] for i in range(len(pool))}




def _dyn_card(item: dict, dyn_data: Optional[dict] = None) -> Optional[dict]:
    """gramviz 动态卡: 命中 item.category 的特化配置 → 对应动画模板;
    否则通用 t2(句子搭建, 取篇内第一条例句自动拆词)兜底 —— 保证每篇教程都有一张会动的卡。
    """
    try:
        cfg = (dyn_data or {}).get("dyns") or []
    except AttributeError:
        cfg = []
    cat = item.get("category", "")
    hit = next((d for d in cfg if cat in (d.get("cats") or [])), None)
    if hit:
        data = {k: v for k, v in hit.items() if k != "cats"}
        return {"type": "dyn", "template": data.pop("template", "t2"),
                "title": data.pop("title", "把规则动起来"),
                "sub": data.pop("sub", ""), "data": data}
    # t2 兜底: 首个小节的第一条例句 → 逐词搭建动画
    micros = ((item.get("teach") or {}).get("micro")) or []
    ex = None
    for m in micros:
        for e in (m.get("examples") or []):
            if e.get("en"):
                ex = e
                break
        if ex:
            break
    if not ex:
        return None
    return {"type": "dyn", "template": "t2",
            "title": "句子是怎么搭起来的？",
            "sub": "词块逐个就位——点任意词块可以听发音",
            "data": {"sentence": ex.get("en", ""), "cn": ex.get("cn", ""),
                     "hl": ex.get("hl") or []}}


# ---------- 造句引导卡(2026-09): 零新数据, 从当节例句/篇例句自动派生 ----------
_WORD_RE = re.compile(r"[A-Za-z][A-Za-z'-]*")


def _stable_shuffle(items: list[str], seed_key: str) -> list[str]:
    """同一例句永远同一乱序(便于复习一致性)。"""
    rng = random.Random(int(hashlib.md5(seed_key.encode("utf-8")).hexdigest(), 16) % (2 ** 32))
    out = items[:]
    rng.shuffle(out)
    if out == items:                       # 恰好原序则头尾换一下
        if len(out) > 1:
            out[0], out[-1] = out[-1], out[0]
    return out


def _pick_word(ex: dict) -> str:
    """挖空词: 优先考点词(hl), 否则最长实词(≥4 字符)。"""
    for w in ex.get("hl") or []:
        w2 = re.sub(r"[^A-Za-z']", "", str(w))
        if len(w2) >= 3:
            return w2
    toks = [t for t in _WORD_RE.findall(ex.get("en") or "") if len(t) >= 4]
    if not toks:
        return ""
    return max(toks, key=len)


def sentence_build_card(ex: dict) -> Optional[dict]:
    """L1 词块重组: 打乱例句单词, 拼回原句。"""
    en = (ex or {}).get("en") or ""
    toks = _WORD_RE.findall(en)
    if not (5 <= len(toks) <= 13):
        return None
    return {"type": "sentence", "mode": "build", "tokens": _stable_shuffle(toks, en),
            "answer": en, "cn": (ex.get("cn") or ""), "hl": ex.get("hl") or []}


def sentence_fill_card(ex: dict, pool: list[str]) -> Optional[dict]:
    """L2 挖词填空: 例句挖掉考点词, 从 3 个词块中选回(池给干扰词)。"""
    en = (ex or {}).get("en") or ""
    w = _pick_word(ex)
    if not w or not re.search(r"\b" + re.escape(w) + r"\b", en, re.I):
        return None
    cand = [x for x in pool if x.lower() != w.lower()]
    rng = random.Random(int(hashlib.md5(("f" + en).encode("utf-8")).hexdigest(), 16) % (2 ** 32))
    dist = rng.sample(cand, min(2, len(cand))) if len(cand) >= 2 else []
    if len(dist) < 2:
        return None
    opts = _stable_shuffle([w] + dist, "o" + en)
    masked = re.sub(r"\b" + re.escape(w) + r"\b", "______", en, count=1, flags=re.I)
    return {"type": "sentence", "mode": "fill", "masked": masked, "answer": w,
            "options": opts, "cn": (ex.get("cn") or ""), "full": en}


def sentence_write_card(ex: dict, topic: str) -> Optional[dict]:
    """L3 自由造句: 给中文情境, 自己写英文 → AI 批改(判句/纠错/示范)。"""
    en = (ex or {}).get("en") or ""
    if not en or len(en.split()) < 4:
        return None
    return {"type": "sentence", "mode": "write", "cn": (ex.get("cn") or ""),
            "topic": topic, "reference": en, "answer": en}


def _example_pool(micros: list) -> list[str]:
    pool = []
    for m in micros:
        for ex in m.get("examples") or []:
            for t in _WORD_RE.findall(ex.get("en") or ""):
                if len(t) >= 4:
                    pool.append(t)
    return list(dict.fromkeys(pool))


def _sentence_cards_for_micro(m: dict, pool: list[str]) -> list[dict]:
    """该小节一张造句卡: 交替 build(词块重组)/fill(挖词), 保证每节都有产出练习。"""
    exs = [e for e in m.get("examples") or [] if (e.get("en") or "").strip()]
    if not exs:
        return []
    first = exs[0]
    if _pick_word(first) and len([t for t in _WORD_RE.findall(first["en"]) if len(t) >= 4]) >= 2:
        card = sentence_fill_card(first, pool) or sentence_build_card(first)
    else:
        card = sentence_build_card(first)
    return [card] if card else []


def build_coach_lesson(item: dict, dyn_data: Optional[dict] = None) -> list[dict]:
    """带教模式卡流：驱动 → 拆骨架 → 微教学(规则/例句) → 收网。

    dyn_data: gramviz 动态演示配置(app/data/gramviz_dyn.json), 命中 category →
    注入 dyn 卡(gramviz 动画); 未命中 → 通用 t2 句子搭建兜底(取篇内首例句)。
    """
    cards: list[dict] = []
    teach = item.get("teach") or {}

    hook = teach.get("hook") or {}
    if hook.get("story") or hook.get("scene") or hook.get("try"):
        cards.append({"type": "hook", "story": hook.get("story", ""),
                      "from": hook.get("from", ""), "promise": hook.get("promise", ""),
                      "scene": hook.get("scene", ""), "try": hook.get("try", "")})

    model = teach.get("model") or {}
    if model.get("analogy") or model.get("skeleton"):
        cards.append({"type": "model", "analogy": model.get("analogy", ""),
                      "skeleton": model.get("skeleton", ""),
                      "mnemonic": model.get("mnemonic", "")})

    dyn = _dyn_card(item, dyn_data)
    if dyn:
        cards.append(dyn)

    micros = teach.get("micro", [])
    pool = _example_pool(micros)                    # 挖词干扰词池(全篇例句词)
    for mi, m in enumerate(micros, 1):
        cards.append({"type": "section", "title": m.get("t", ""), "num": f"{mi}"})
        if m.get("rule"):
            cards.append({"type": "rule", "content": m["rule"]})
        for ex in m.get("examples", []):
            en = ex.get("en", "")
            cards.append({"type": "example", "en": en,
                          "cn": ex.get("cn", ""), "hl": ex.get("hl") or [],
                          "note": ex.get("note", ""),
                          "roles": _roles_for(en)})   # 句子成分色
        # 造句引导(2026-09): 每节一张(词块重组/挖词填空自动交替), 教材式"本节一练产出"
        for sc in _sentence_cards_for_micro(m, pool):
            cards.append(sc)
        fl = m.get("follow")
        # CEO 拍板(2026-09): 取消教程内题目练习 —— follow 跟做卡不再生成(数据保留)
        if False and fl and (fl.get("q")):
            fb = _follow_build(fl.get("answer", ""), fl.get("hint", ""))
            cards.append({"type": "follow", "q": fl.get("q", ""),
                          "options": fb["options"],
                          "meta": fb["meta"],
                          "answer": fl.get("answer", ""),
                          "why": fl.get("why", ""),
                          "hint": fl.get("hint", ""),
                          "fill": False})

    # CEO 拍板(2026-09): 取消教程内题目练习 —— produce 回译卡不再生成(数据保留)
    # for pr in teach.get("produce", []):
    #     if pr.get("cn"):
    #         cards.append({"type": "produce", "cn": pr.get("cn", ""),
    #                       "hint": pr.get("hint", ""), "answer": pr.get("answer", ""),
    #                       "why": pr.get("why", "")})

    # 坑/常见错误(顶层字段, teach 篇也带): 展示层"先猜错在哪"由前端交互
    for pit in item.get("pitfalls", []):
        cards.append({"type": "pitfall", "content": pit})
    for mk in item.get("mistakes", []):
        cards.append({"type": "mistake", "wrong": mk.get("wrong", ""),
                      "right": mk.get("right", ""), "why": mk.get("why", "")})

    wrap = teach.get("wrap") or {}
    if wrap.get("summary"):
        # 收尾前: 综合自由造句(AI 批改)——用末节末条例句的中文情境
        all_ex = [e for m in micros for e in (m.get("examples") or []) if (e.get("en") or "").strip()]
        if all_ex:
            topic = (micros[-1].get("t", "") if micros else "") or item.get("title", "")
            wc = sentence_write_card(all_ex[-1], topic)
            if wc:
                cards.append(wc)
        cards.append({"type": "wrap", "summary": wrap.get("summary", ""),
                      "review": wrap.get("review", "")})

    return cards



def _split_en_cn(line: str) -> tuple[str, str]:
    """拆分英中对照行 → (英文, 中文)。宽松：取最长英文段 + 其余中文。"""
    ens = _EN_SEG.findall(line)
    en = max(ens, key=len) if ens else ""
    cn = line.replace(en, "", 1).strip(" 　·—")
    return en.strip(), cn


def lesson_stats(cards: list[dict]) -> dict:
    n_ex = sum(1 for c in cards if c["type"] == "example")
    n_sec = sum(1 for c in cards if c["type"] == "section")
    return {"cards": len(cards), "sections": n_sec, "examples": n_ex}

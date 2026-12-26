# -*- coding: utf-8 -*-
"""\u9898\u76ee\u751f\u8bcd\u5de5\u5177\uff1a\u5206\u8bcd / \u771f\u9898\u8003\u9891\u7edf\u8ba1 / \u751f\u8bcd\u63d0\u53d6\u8fc7\u6ee4 / \u8f7b\u91cf\u515c\u5e95\u8bcd\u5178\u3002"""
import json
import logging
import re

logger = logging.getLogger(__name__)
import threading
from collections import Counter
from pathlib import Path

_DATA = Path(__file__).resolve().parent.parent / "data"

# \u5e38\u89c1\u82f1\u8bed\u505c\u7528\u8bcd\uff08\u4e0d\u53c2\u4e0e\u8003\u9891\u7edf\u8ba1\u4e0e\u751f\u8bcd\u63d0\u53d6\uff09
_STOPWORDS = set("""a an the and or but if then else when while for nor so yet both either neither
not only just also too very much many more most little few less least some any no none all each every
of in on at by to from with without about into through during before after above below between among
is are was were be been being am do does did done doing have has had having will would shall should
can could may might must ought need dare
i you he she it we they them him her his its our your their my me us
this that these those there here where who whom whose which what why how
as like than then so such same
up down out off over under again once further
because although though while whereas
not no nor never
s t ll re ve d m
""".split())

_WORD_RE = re.compile(r"[A-Za-z][A-Za-z'\u2019-]*")

# \u8f7b\u91cf\u8fd8\u539f\uff1a\u5e38\u89c1\u540e\u7f00\u2192\u539f\u5f62\u5019\u9009
_SUFFIXES = [("ies", "y"), ("es", ""), ("s", ""), ("ed", ""), ("ing", ""),
             ("ly", ""), ("er", ""), ("est", ""), ("\'s", ""), ("\u2019s", "")]


def _norm(w: str) -> str:
    return (w or "").strip().lower().strip("'\u2019-")


def tokenize(text: str) -> list[str]:
    """\u4ece\u6587\u672c\u63d0\u53d6\u82f1\u6587\u5355\u8bcd\uff08\u5c0f\u5199\u3001\u53bb\u6807\u70b9\u3001\u8df3\u8fc7\u7eaf\u6570\u5b57/\u7f29\u5199\uff09\u3002"""
    out = []
    for raw in _WORD_RE.findall(text or ""):
        w = _norm(raw)
        if len(w) < 3 or not w.isalpha():
            continue
        if w in _STOPWORDS:
            continue
        out.append(w)
    return out


def stem_candidates(word: str) -> list[str]:
    """\u8f7b\u91cf\u540e\u7f00\u8fd8\u539f\u5019\u9009\uff08running\u2192run\uff09\u3002"""
    w = _norm(word)
    cands = [w]
    for suf, strip in _SUFFIXES:
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            base = w[: -len(suf)] + strip
            if base not in cands:
                cands.append(base)
    return cands


def exam_freq_map() -> dict:
    """\u4ece\u771f\u9898\u5e93\u7edf\u8ba1\u8bcd\u9891\uff1a{word: count}\uff08\u5305\u542b\u9898\u5e72+\u9009\u9879+passage\uff09\u3002"""
    texts = []
    try:
        bank = json.loads((_DATA / "exam_bank.json").read_text(encoding="utf-8"))
        for paper in bank:
            for sec in paper.get("sections", []):
                if sec.get("passage"):
                    texts.append(sec["passage"])
                for q in sec.get("questions", []):
                    texts.append(q.get("question", ""))
                    for v in (q.get("options") or {}).values():
                        texts.append(v)
    except Exception:
        return {}
    return Counter(w for t in texts for w in tokenize(t))


def build_library_index(db) -> tuple[set, set]:
    """\u8bcd\u5e93\u5c0f\u5199\u96c6\u5408 + \u5df2\u5b66/\u5df2\u6536\u85cf\u8bcd\u96c6\u5408\uff08\u6709 review_state \u5373\u7b97\uff09\u3002"""
    rows = db._query("SELECT LOWER(word), id FROM words") if hasattr(db, "_query") else []
    lib = {r[0] for r in rows}
    learned = set()
    if db is not None:
        try:
            rs = db._query("SELECT w.word FROM review_state r JOIN words w ON w.id=r.word_id")
            learned = {r[0].lower() for r in rs}
        except Exception:
            learned = set()
    return lib, learned


def extract_unknown(db, texts: list[str], learned_extra: set | None = None,
                    limit: int = 30) -> list[dict]:
    """\u4ece\u9898\u76ee\u6587\u672c\u63d0\u53d6\u751f\u8bcd\uff1a\u8fc7\u6ee4\u505c\u7528\u8bcd/\u5df2\u5b66/\u5df2\u6536\u85cf\uff0c\u6309\u9891\u6b21\u6392\u5e8f\u3002
    \u8fd4\u56de [{word, count, in_library, meaning, phonetic}]\u3002
    """
    cnt = Counter(w for t in (texts or []) for w in tokenize(t))
    if not cnt:
        return []
    lib, learned = build_library_index(db)
    learned |= learned_extra or set()
    # \u5df2\u6536\u85cf\uff08vocab_notes\uff09
    noted = set()
    if db is not None:
        try:
            for r in db._query("SELECT LOWER(word) FROM vocab_notes"):
                noted.add(r[0])
        except Exception:
            logger.debug("vocab_notes 读取失败", exc_info=True)
    out = []
    for w, c in cnt.most_common(200):
        if w in learned or w in noted:
            continue
        cands = lemmatize_candidates(w, lib)
        in_lib = bool(cands)
        info = None
        if in_lib:
            info = db.word_lookup(w) if db is not None else None
            if info is None:
                info = db.word_lookup(cands[0]) if db is not None else None
        # \u63a8\u8350\u539f\u5f62\uff08playing\u2192play\uff09\uff0c\u6536\u85cf\u65f6\u5f52\u5e76\u5230\u8bcd\u5e93\u539f\u5f62
        rec = w
        if in_lib:
            rec = (info or {}).get("lemma") or (cands[0] if cands else w)
        out.append({
            "word": rec, "count": c, "in_library": in_lib,
            "meaning": (info or {}).get("meaning", "") if in_lib else "",
            "phonetic": (info or {}).get("phonetic", "") if in_lib else "",
            "exam_freq": (info or {}).get("exam_freq", 0) if in_lib else 0,
        })
        if len(out) >= limit:
            break
    return out


# \u8f7b\u91cf\u515c\u5e95\u8bcd\u5178\uff1a\u8bcd\u5e93\u5916\u5e38\u89c1\u8d85\u7eb2\u8bcd\uff08\u53ef\u6269\u5c55\uff09
_FALLBACK = {
    "awesome": "\u68d2\u6781\u4e86\uff1b\u4ee4\u4eba\u60ca\u53f9\u7684", "actually": "\u5b9e\u9645\u4e0a\uff1b\u5176\u5b9e",
    "probably": "\u53ef\u80fd\uff1b\u5927\u6982", "especially": "\u5c24\u5176\uff1b\u7279\u522b",
    "experience": "\u7ecf\u5386\uff1b\u7ecf\u9a8c", "important": "\u91cd\u8981\u7684", "different": "\u4e0d\u540c\u7684",
    "government": "\u653f\u5e9c", "environment": "\u73af\u5883", "education": "\u6559\u80b2",
    "technology": "\u6280\u672f", "knowledge": "\u77e5\u8bc6", "language": "\u8bed\u8a00",
    "practice": "\u7ec3\u4e60\uff1b\u5b9e\u8df5", "improve": "\u6539\u5584\uff1b\u63d0\u9ad8", "develop": "\u53d1\u5c55\uff1b\u57f9\u517b",
    "provide": "\u63d0\u4f9b", "protect": "\u4fdd\u62a4", "respect": "\u5c0a\u91cd", "suggest": "\u5efa\u8bae",
    "achieve": "\u5b9e\u73b0\uff1b\u8fbe\u5230", "succeed": "\u6210\u529f", "failure": "\u5931\u8d25",
    "challenge": "\u6311\u6218", "opportunity": "\u673a\u4f1a", "society": "\u793e\u4f1a",
    "culture": "\u6587\u5316", "history": "\u5386\u53f2", "science": "\u79d1\u5b66", "research": "\u7814\u7a76",
    "result": "\u7ed3\u679c", "reason": "\u539f\u56e0", "decision": "\u51b3\u5b9a", "opinion": "\u610f\u89c1",
    "situation": "\u60c5\u51b5", "condition": "\u6761\u4ef6", "problem": "\u95ee\u9898", "solution": "\u89e3\u51b3\u65b9\u6cd5",
    "ability": "\u80fd\u529b", "attention": "\u6ce8\u610f\u529b", "communication": "\u6c9f\u901a",
    "competition": "\u7ade\u4e89", "international": "\u56fd\u9645\u7684", "national": "\u56fd\u5bb6\u7684",
    "personal": "\u4e2a\u4eba\u7684", "social": "\u793e\u4f1a\u7684", "special": "\u7279\u6b8a\u7684",
    "traditional": "\u4f20\u7edf\u7684", "modern": "\u73b0\u4ee3\u7684", "popular": "\u53d7\u6b22\u8fce\u7684",
    "famous": "\u8457\u540d\u7684", "healthy": "\u5065\u5eb7\u7684", "successful": "\u6210\u529f\u7684",
    "comfortable": "\u8212\u9002\u7684", "convenient": "\u65b9\u4fbf\u7684", "difficult": "\u56f0\u96be\u7684",
    "dangerous": "\u5371\u9669\u7684", "necessary": "\u5fc5\u8981\u7684", "possible": "\u53ef\u80fd\u7684",
    "available": "\u53ef\u7528\u7684", "responsible": "\u8d1f\u8d23\u7684", "independent": "\u72ec\u7acb\u7684",
    "although": "\u5c3d\u7ba1", "however": "\u7136\u800c", "therefore": "\u56e0\u6b64",
    "moreover": "\u6b64\u5916", "furthermore": "\u800c\u4e14", "meanwhile": "\u4e0e\u6b64\u540c\u65f6",
    "beyond": "\u8d85\u8fc7", "despite": "\u5c3d\u7ba1", "throughout": "\u8d2f\u7a7f",
    "various": "\u5404\u79cd\u5404\u6837\u7684", "several": "\u51e0\u4e2a", "majority": "\u5927\u591a\u6570",
    "minority": "\u5c11\u6570", "average": "\u5e73\u5747", "environment": "\u73af\u5883",
    "influence": "\u5f71\u54cd", "behavior": "\u884c\u4e3a", "benefit": "\u597d\u5904\uff1b\u76ca\u5904",
    "advantage": "\u4f18\u52bf", "disadvantage": "\u52a3\u52bf", "purpose": "\u76ee\u7684",
    "process": "\u8fc7\u7a0b", "progress": "\u8fdb\u6b65", "quality": "\u8d28\u91cf", "quantity": "\u6570\u91cf",
    "standard": "\u6807\u51c6", "system": "\u7cfb\u7edf", "method": "\u65b9\u6cd5", "material": "\u6750\u6599",
    "energy": "\u80fd\u91cf", "pressure": "\u538b\u529b", "success": "\u6210\u529f", "effort": "\u52aa\u529b",
    "support": "\u652f\u6301", "require": "\u9700\u8981", "include": "\u5305\u62ec", "contain": "\u5305\u542b",
    "increase": "\u589e\u52a0", "decrease": "\u51cf\u5c11", "reduce": "\u51cf\u5c11", "compare": "\u6bd4\u8f83",
    "consider": "\u8003\u8651", "continue": "\u7ee7\u7eed", "decide": "\u51b3\u5b9a", "describe": "\u63cf\u8ff0",
    "explain": "\u89e3\u91ca", "express": "\u8868\u8fbe", "follow": "\u8ddf\u968f", "happen": "\u53d1\u751f",
    "imagine": "\u60f3\u8c61", "mention": "\u63d0\u5230", "notice": "\u6ce8\u610f", "prevent": "\u9632\u6b62",
    "realize": "\u610f\u8bc6\u5230", "receive": "\u6536\u5230", "remember": "\u8bb0\u5f97", "seem": "\u4f3c\u4e4e",
    "spend": "\u82b1\u8d39", "understand": "\u7406\u89e3", "wonder": "\u60f3\u77e5\u9053", "worry": "\u62c5\u5fc3",
}


def fallback_meaning(word: str) -> str:
    return _FALLBACK.get(_norm(word), "")


# ---------- \u8bcd\u5f62\u8fd8\u539f\uff08\u8986\u76d6\u6240\u6709\u53d8\u5f62\uff1a\u89c4\u5219 + \u4e0d\u89c4\u5219 + \u53cc\u5199/y\u53d8\u5316 + \u62fc\u5199\u9a8c\u8bc1\uff09 ----------
# \u89c4\u5219\u540e\u7f00\u8868\uff1a(suffix, replacement)\uff0c\u4f18\u5148\u7ea7\u4ece\u9ad8\u5230\u4f4e
_RULES = [
    ("ves", "fe"), ("ves", "f"),   # knives\u2192knife, halves\u2192half, leaves\u2192leaf
    ("ies", "y"),                  # studies\u2192study, families\u2192family
    ("ied", "y"),                  # studied\u2192study, carried\u2192carry
    ("ier", "y"),                  # happier\u2192happy, earlier\u2192early
    ("iest", "y"),                 # happiest\u2192happy
    ("es", ""),                    # boxes\u2192box, watches\u2192watch, goes\u2192go
    ("s", ""),                     # cats\u2192cat, plays\u2192play
    ("ing", "e"),                  # making\u2192make, writing\u2192write
    ("ing", ""),                   # going\u2192go
    ("ed", "e"),                   # liked\u2192like, hoped\u2192hope
    ("ed", ""),                    # played\u2192play
    ("er", "e"),                   # nicer\u2192nice, larger\u2192large
    ("er", ""),                    # faster\u2192fast
    ("est", "e"),                  # nicest\u2192nice
    ("est", ""),                   # fastest\u2192fast
    ("ly", "y"),                   # happily\u2192happy, easily\u2192easy
    ("ly", "le"),                  # simply\u2192simple, gently\u2192gentle
    ("ly", "e"),                   # truly\u2192true, wholly\u2192whole
    ("ly", ""),                    # quickly\u2192quick
]
# \u4e0d\u89c4\u5219\u53d8\u5f62\uff08\u53cd\u5411\u7d22\u5f15\uff1a\u53d8\u5f62\u2192\u539f\u5f62\u5019\u9009\u5217\u8868\uff09\uff0c\u8865 word_forms.json \u7f3a\u5931
_IRREGULAR = {
    "am": ["be"], "is": ["be"], "are": ["be"], "was": ["be"], "were": ["be"],
    "been": ["be"], "being": ["be"],
    "has": ["have"], "had": ["have"], "having": ["have"],
    "does": ["do"], "did": ["do"], "done": ["do"], "doing": ["do"],
    "went": ["go"], "gone": ["go"], "going": ["go"],
    "saw": ["see"], "seen": ["see"], "seeing": ["see"],
    "took": ["take"], "taken": ["take"], "taking": ["take"],
    "came": ["come"], "coming": ["come"],
    "gave": ["give"], "given": ["give"], "giving": ["give"],
    "got": ["get"], "gotten": ["get"], "getting": ["get"],
    "made": ["make"], "making": ["make"],
    "knew": ["know"], "known": ["know"], "knowing": ["know"],
    "thought": ["think"], "thinking": ["think"],
    "found": ["find"], "finding": ["find"],
    "told": ["tell"], "telling": ["tell"],
    "became": ["become"], "becoming": ["become"],
    "showed": ["show"], "shown": ["show"], "showing": ["show"],
    "left": ["leave"], "leaving": ["leave"],
    "felt": ["feel"], "feeling": ["feel"],
    "brought": ["bring"], "bringing": ["bring"],
    "began": ["begin"], "begun": ["begin"], "beginning": ["begin"],
    "kept": ["keep"], "keeping": ["keep"],
    "held": ["hold"], "holding": ["hold"],
    "wrote": ["write"], "written": ["write"], "writing": ["write"],
    "stood": ["stand"], "standing": ["stand"],
    "heard": ["hear"], "hearing": ["hear"],
    "meant": ["mean"], "meaning": ["mean"],
    "met": ["meet"], "meeting": ["meet"],
    "ran": ["run"], "running": ["run"],
    "paid": ["pay"], "paying": ["pay"],
    "sat": ["sit"], "sitting": ["sit"],
    "spoke": ["speak"], "spoken": ["speak"], "speaking": ["speak"],
    "lay": ["lie", "lay"], "laid": ["lay", "lie"], "lain": ["lie"], "lying": ["lie"],
    "led": ["lead"], "leading": ["lead"],
    "read": ["read"], "reading": ["read"],
    "grew": ["grow"], "grown": ["grow"], "growing": ["grow"],
    "lost": ["lose"], "losing": ["lose"],
    "fell": ["fall"], "fallen": ["fall"], "falling": ["fall"],
    "sent": ["send"], "sending": ["send"],
    "built": ["build"], "building": ["build"],
    "understood": ["understand"], "understanding": ["understand"],
    "drew": ["draw"], "drawn": ["draw"], "drawing": ["draw"],
    "broke": ["break"], "broken": ["break"], "breaking": ["break"],
    "spent": ["spend"], "spending": ["spend"],
    "rose": ["rise"], "risen": ["rise"], "rising": ["rise"],
    "drove": ["drive"], "driven": ["drive"], "driving": ["drive"],
    "bought": ["buy"], "buying": ["buy"],
    "wore": ["wear"], "worn": ["wear"], "wearing": ["wear"],
    "chose": ["choose"], "chosen": ["choose"], "choosing": ["choose"],
    "caught": ["catch"], "catching": ["catch"],
    "won": ["win"], "winning": ["win"],
    "taught": ["teach"], "teaching": ["teach"],
    "ate": ["eat"], "eaten": ["eat"], "eating": ["eat"],
    "drank": ["drink"], "drunk": ["drink"], "drinking": ["drink"],
    "sang": ["sing"], "sung": ["sing"], "singing": ["sing"],
    "swam": ["swim"], "swum": ["swim"], "swimming": ["swim"],
    "rode": ["ride"], "ridden": ["ride"], "riding": ["ride"],
    "flew": ["fly"], "flown": ["fly"], "flying": ["fly"],
    "threw": ["throw"], "thrown": ["throw"], "throwing": ["throw"],
    "forgot": ["forget"], "forgotten": ["forget"], "forgetting": ["forget"],
    "hit": ["hit"], "hitting": ["hit"],
    "hurt": ["hurt"], "hurting": ["hurt"],
    "cost": ["cost"], "costing": ["cost"],
    "cut": ["cut"], "cutting": ["cut"],
    "put": ["put"], "putting": ["put"],
    "sold": ["sell"], "selling": ["sell"],
    "fought": ["fight"], "fighting": ["fight"],
    "hid": ["hide"], "hidden": ["hide"], "hiding": ["hide"],
    "blew": ["blow"], "blown": ["blow"], "blowing": ["blow"],
    "knew": ["know"], "threw": ["throw"],
    "children": ["child"], "men": ["man"], "women": ["woman"],
    "feet": ["foot"], "teeth": ["tooth"], "geese": ["goose"],
    "mice": ["mouse"], "oxen": ["ox"], "people": ["person"],
    "better": ["good", "well"], "best": ["good", "well"],
    "worse": ["bad", "badly"], "worst": ["bad", "badly"],
    "more": ["much", "many"], "most": ["much", "many"],
    "less": ["little"], "least": ["little"],
    "farther": ["far"], "farthest": ["far"],
    "further": ["far"], "furthest": ["far"],
    "elder": ["old"], "eldest": ["old"], "older": ["old"], "oldest": ["old"],
}


def _rule_candidates(w: str) -> list:
    """\u89c4\u5219\u53d8\u5f62\u8fd8\u539f\uff1a\u540e\u7f00\u524a\u79bb + y/i/e \u53d8\u5316 + \u53cc\u5199\u8fd8\u539f\u3002"""
    out = []
    wl = w.lower()
    for suf, repl in _RULES:
        if wl.endswith(suf) and len(wl) - len(suf) >= 2:
            base = wl[:-len(suf)] + repl
            if base != wl:
                out.append(base)
                # \u53cc\u5199\u8fd8\u539f\uff1arunning\u2192runn\u2192run, stopped\u2192stopp\u2192stop
                if len(base) >= 4 and base[-1] == base[-2]:
                    out.append(base[:-1])
    return out


def lemmatize_candidates(word: str, lib_set: set) -> list:
    """\u8bcd\u5f62\u8fd8\u539f\u5019\u9009\u539f\u5f62\u5217\u8868\uff08\u4ec5\u4fdd\u7559\u5728\u8bcd\u5e93\u4e2d\u7684\uff09\uff0c\u4f18\u5148\u7ea7\uff1a
    word_forms \u7cbe\u786e\u547d\u4e2d > \u4e0d\u89c4\u5219\u8868 > \u89c4\u5219\u8fd8\u539f\u3002
    """
    w = (word or "").strip().lower()
    if not w or not w.isalpha():
        return []
    if w in lib_set:
        return [w]
    seen, out = set(), []
    # 1) word_forms \u5bb6\u65cf
    try:
        from .word_forms import lookup as _wf_lookup
        fam = _wf_lookup(w)
        if fam and fam.get("base"):
            b = fam["base"].lower()
            if b in lib_set and b not in seen:
                out.append(b); seen.add(b)
    except Exception:
        logger.debug("lemma 候选失败 word=%s", word, exc_info=True)
    # 2) \u4e0d\u89c4\u5219\u8868
    for b in _IRREGULAR.get(w, []):
        if b in lib_set and b not in seen:
            out.append(b); seen.add(b)
    # 3) \u89c4\u5219\u8fd8\u539f
    for b in _rule_candidates(w):
        if b in lib_set and b not in seen:
            out.append(b); seen.add(b)
    return out


def collect_question_words(db, question: str = "", options: dict | None = None,
                           source: str = "") -> dict:
    """\u7b54\u9519\u81ea\u52a8\u6536\u751f\u8bcd\uff1a\u628a\u9898\u5e72+\u9009\u9879\u91cc\u6ca1\u5b66\u8fc7\u7684\u5355\u8bcd\u5168\u90e8\u6536\u8fdb\u751f\u8bcd\u672c/\u590d\u4e60\u961f\u5217\u3002
    \u8bcd\u5e93\u5185 \u2192 \u590d\u4e60\u961f\u5217\uff08\u660e\u5929\u590d\u4e60\uff09\uff1b\u8bcd\u5e93\u5916 \u2192 vocab_notes\u3002
    \u8fd4\u56de {"collected": \u65b0\u6536\u51e0\u4e2a, "already": \u5df2\u6709\u51e0\u4e2a, "words": \u65b0\u6536\u8bcd\u5217\u8868}\u3002
    """
    texts = [(question or "").strip()] + [str(v) for v in (options or {}).values() if v]
    cnt = Counter(w for t in texts for w in tokenize(t))
    if not cnt or db is None:
        return {"collected": 0, "already": 0, "words": []}
    # \u5df2\u5b66/\u5df2\u6536\u85cf\u96c6\u5408
    learned = set()
    try:
        for r in db._query("SELECT LOWER(w.word) FROM review_state r JOIN words w ON w.id=r.word_id"):
            learned.add(r[0])
    except Exception:
        logger.debug("已学词读取失败", exc_info=True)
    try:
        for r in db._query("SELECT LOWER(word) FROM vocab_notes"):
            learned.add(r[0])
    except Exception:
        logger.debug("vocab_notes 读取失败(生词提取降级)", exc_info=True)
    try:
        for r in db._query("SELECT word_key FROM learning_pins"):
            learned.add(r[0])
    except Exception:
        logger.debug("learning_pins 读取失败(生词提取降级)", exc_info=True)
    collected, already, rejected, words = 0, 0, 0, []
    for w, _c in cnt.most_common():
        if w in learned:
            already += 1
            continue
        try:
            res = db.collect_word(w, source=source, auto=True)
            if res.get("collected"):
                collected += 1
                words.append(res.get("word", w))
            elif res.get("already"):
                already += 1
            else:
                rejected += 1
            learned.add(w)
        except Exception:
            logger.debug("生词收集失败", exc_info=True)
            rejected += 1
    return {"collected": collected, "already": already,
            "rejected": rejected, "words": words[:20]}

# -*- coding: utf-8 -*-
"""补丁：word_affix 增加 sibling_words + decks.py 增加 /api/vocab/graph 星链接口。"""
import sys

def patch(path, pairs, must_all=True):
    raw = open(path, "rb").read()
    bom = raw.startswith(b"\xef\xbb\xbf")
    text = raw.decode("utf-8-sig")
    ok = []
    for old, new in pairs:
        if old not in text:
            print("[MISS] %s: %r" % (path, old[:70]))
            ok.append(False)
            continue
        text = text.replace(old, new, 1)
        ok.append(True)
        print("[OK] %s" % path)
    if must_all and not all(ok):
        print("[ABORT] %s" % path)
        return False
    open(path, "wb").write(text.encode("utf-8-sig" if bom else "utf-8"))
    print("[SAVED] %s (bom=%s)" % (path, bom))
    return True

# ---- word_affix.py: sibling_words ----
ok1 = patch("backend/app/core/word_affix.py", [
    ("""    return out[:limit]
""",
     """    return out[:limit]


def sibling_words(word: str, limit: int = 6) -> list[str]:
    \"\"\"同根兄弟词：与当前词共享词根、且存在于词库的词（不含自己）。\"\"\"
    w = (word or "").strip().lower()
    if len(w) < 3:
        return []
    a = analyze(w)
    root = a["root"] if a else w
    if len(root) < 3:
        return []
    words = _word_set()
    out = []
    for cand in sorted(words):
        if cand == w:
            continue
        if cand.startswith(root) and len(cand) > len(root):
            out.append(cand)
            if len(out) >= limit:
                break
    return out
"""),
])

# ---- decks.py: /api/vocab/graph ----
ok2 = patch("backend/app/routers/decks.py", [
    ("""@router.get("/vocab/detail")""",
     """@router.get("/vocab/graph")
def word_graph(word: str, request: Request):
    \"\"\"单词关系星链图：中心词 + 词根/前后缀/派生/同根兄弟/变形/形近/谐音 节点。\"\"\"
    from ..core.word_affix import analyze as affix_analyze, related_words as affix_related, sibling_words as affix_siblings
    w = (word or "").strip()
    if not w:
        return {"center": None, "groups": {}}
    a = affix_analyze(w)
    groups: dict[str, list] = {
        "prefix": [], "root": [], "suffix": [], "derived": [],
        "siblings": [], "forms": [], "confusable": [], "homophone": [],
    }
    if a:
        if a.get("prefix"):
            groups["prefix"].append({"word": a["prefix"], "zh": a.get("prefix_mean", "")})
        if a.get("root"):
            groups["root"].append({"word": a["root"], "zh": a.get("root_mean", "")})
        if a.get("suffix"):
            groups["suffix"].append({"word": a["suffix"], "zh": a.get("suffix_mean", "")})
    for rw in (affix_related(w) or []):
        groups["derived"].append({"word": rw, "zh": ""})
    for sw in (affix_siblings(w, limit=6) or []):
        groups["siblings"].append({"word": sw, "zh": ""})
    wf = forms_lookup(w)
    if wf and wf.get("forms"):
        for f in wf["forms"][:6]:
            if f.get("form") and f["form"].lower() != w.lower():
                groups["forms"].append({"word": f["form"], "zh": f.get("zh", "")})
    cf = mem_confusable(w)
    if cf:
        for g in cf:
            for cw in g.get("words", []):
                if cw.lower() != w.lower() and len(groups["confusable"]) < 6:
                    groups["confusable"].append({"word": cw, "zh": g.get("zh", "")})
    hm = mem_homophone(w)
    if hm:
        groups["homophone"].append({"word": hm["word"], "zh": hm.get("text", "")})

    # 批量补释义（悬停提示用）
    db = request.app.state.db
    all_w = []
    for g in groups.values():
        all_w.extend(n["word"] for n in g)
    mm: dict[str, str] = {}
    if all_w:
        qmarks = ",".join("?" * len(all_w))
        try:
            for r in db._query(
                "SELECT LOWER(word), meaning FROM words WHERE LOWER(word) IN (" + qmarks + ")",
                [x.lower() for x in all_w]):
                mm[r[0]] = r[1] or ""
        except Exception:
            mm = {}
    for g in groups.values():
        for n in g:
            if not n["zh"]:
                n["zh"] = mm.get(n["word"].lower(), "")

    center = {"word": w, "phonetic": "", "zh": ""}
    cr = db._query("SELECT word, phonetic, meaning FROM words WHERE LOWER(word)=? LIMIT 1", (w.lower(),))
    if cr:
        center = {"word": cr[0][0], "phonetic": cr[0][1] or "", "zh": cr[0][2] or ""}
    return {"center": center, "groups": groups}


@router.get("/vocab/detail")"""),
])

sys.exit(0 if (ok1 and ok2) else 1)

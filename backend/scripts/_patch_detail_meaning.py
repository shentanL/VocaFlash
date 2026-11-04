# -*- coding: utf-8 -*-
"""补丁：/api/vocab/detail 补充 meaning + phonetic。"""
import sys

path = "backend/app/routers/decks.py"
raw = open(path, "rb").read()
bom = raw.startswith(b"\xef\xbb\xbf")
text = raw.decode("utf-8-sig")

old = """@router.get("/vocab/detail")
def word_detail(word: str):
    \"\"\"单词详情（不背单词式）：词根词缀 + 派生词 + 熟词僻义。\"\"\"
    from ..core.word_affix import analyze as affix_analyze, related_words as affix_related
    from ..core.word_examples import examples_for
    w = (word or "").strip()
    poly = next((p for p in vocab_features.polysemy()
                 if p["word"].lower() == w.lower()), None)
    return {"word": w, "affix": affix_analyze(w) if w else None,
            "related": affix_related(w) if w else [],
            "polysemy": poly,
            "homophone": mem_homophone(w),
            "confusable": mem_confusable(w),
            "word_forms": forms_lookup(w),
            "examples": examples_for(w, "")}"""
new = """@router.get("/vocab/detail")
def word_detail(word: str, request: Request):
    \"\"\"单词详情（不背单词式）：词根词缀 + 派生词 + 熟词僻义 + 音标释义。\"\"\"
    from ..core.word_affix import analyze as affix_analyze, related_words as affix_related
    from ..core.word_examples import examples_for
    w = (word or "").strip()
    poly = next((p for p in vocab_features.polysemy()
                 if p["word"].lower() == w.lower()), None)
    phonetic = meaning = ""
    if w:
        db = request.app.state.db
        row = db._query(
            "SELECT phonetic, meaning FROM words WHERE LOWER(word)=? LIMIT 1", (w.lower(),))
        if row:
            phonetic = row[0][0] or ""
            meaning = row[0][1] or ""
    return {"word": w, "phonetic": phonetic, "meaning": meaning,
            "affix": affix_analyze(w) if w else None,
            "related": affix_related(w) if w else [],
            "polysemy": poly,
            "homophone": mem_homophone(w),
            "confusable": mem_confusable(w),
            "word_forms": forms_lookup(w),
            "examples": examples_for(w, "")}"""

if old not in text:
    print("[MISS] word_detail anchor not found")
    sys.exit(1)
text = text.replace(old, new, 1)
open(path, "wb").write(text.encode("utf-8-sig" if bom else "utf-8"))
print("[OK] detail now returns meaning+phonetic")

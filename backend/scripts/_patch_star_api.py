# -*- coding: utf-8 -*-
"""补丁：decks.py 增加 /api/vocab/star 全词库星链数据接口。"""
import sys

path = "backend/app/routers/decks.py"
raw = open(path, "rb").read()
bom = raw.startswith(b"\xef\xbb\xbf")
text = raw.decode("utf-8-sig")

anchor = "@router.get(\"/vocab/detail\")"
new = """@router.get(\"/vocab/star\")
def word_star(deck_key: str = \"zhuanshengben\", request: Request = None):
    \"\"\"全词库星链：返回该词库全部单词（分层 + 词根分组 + 词根含义），供全屏星系图渲染。\"\"\"
    from ..core.word_affix import analyze as affix_analyze, ROOT_MEANINGS
    db = request.app.state.db
    deck_id = db._deck_id(deck_key or \"zhuanshengben\")
    if deck_id is None:
        raise HTTPException(404, f\"未知词库: {deck_key}\")
    rows = db._query(
        \"SELECT word, exam_freq FROM words WHERE deck_id=? AND LENGTH(word) BETWEEN 3 AND 20\",
        (deck_id,))
    _TIER = {\"basic\": 0, \"core\": 1, \"advanced\": 2}
    words = []
    root_set: set[str] = set()
    for w, freq in rows:
        if not w or not w.isalpha() or w.isupper():
            continue
        a = affix_analyze(w)
        root = (a[\"root\"] if a and a.get(\"root\") else \"\").lower()
        if root:
            root_set.add(root)
        words.append({\"w\": w, \"t\": _TIER.get(vocab_features.tier_of(w), 1),
                      \"f\": int(freq or 0), \"r\": root})
    roots = {r: ROOT_MEANINGS.get(r, \"\") for r in sorted(root_set)}
    return {\"deck_key\": deck_key, \"count\": len(words), \"words\": words, \"roots\": roots}


@router.get(\"/vocab/detail\")"""

if anchor not in text:
    print("[MISS] anchor not found")
    sys.exit(1)
text = text.replace(anchor, new, 1)
open(path, "wb").write(text.encode("utf-8-sig" if bom else "utf-8"))
print("[OK] /api/vocab/star added (bom=%s)" % bom)

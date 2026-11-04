# -*- coding: utf-8 -*-
"""补丁：背单词自动屏蔽 3字母及以下 + 过于基础的功能词。"""
import sys

path = "backend/app/db.py"
raw = open(path, "rb").read()
bom = raw.startswith(b"\xef\xbb\xbf")
text = raw.decode("utf-8-sig")

pairs = [
    # 1) 模块级屏蔽常量
    ("""from .core.sm2 import DEFAULT_EASE
""",
     """from .core.sm2 import DEFAULT_EASE

# 背单词屏蔽：长度≤3（"三位数"）+ 过于基础的功能词（代词/be/助动词/情态/介词/疑问词/数字序数）。
# 这类词学渣也绝不可能不会，出现在卡片里只会浪费时间。
BLOCKED_WORDS = frozenset(\"\"\"
this that these those they them their there here where what when which who why how
being been have has had does could would should might must shall
about after before between because through under upon into with without from
first second third four five seven eight nine
\"\"\".split())
"""),
    # 2) 类方法 _blocked_cond（放在 _deck_id 之前）
    ("""    def _deck_id(self, deck_key: str) -> Optional[int]:""",
     """    def _blocked_cond(self, alias: str = "w") -> str:
        \"\"\"背单词屏蔽条件：三个字母及以下 + 过于基础的功能词。\"\"\"
        items = ",".join("'%s'" % w for w in BLOCKED_WORDS)
        return " AND LENGTH(%s.word) >= 4 AND LOWER(%s.word) NOT IN (%s)" % (alias, alias, items)

    def _deck_id(self, deck_key: str) -> Optional[int]:"""),
    # 3) due_words
    ("""            " WHERE w.deck_id=? AND r.due_date <= ? ORDER BY r.due_date ASC LIMIT ?",""",
     """            " WHERE w.deck_id=? AND r.due_date <= ?" + self._blocked_cond("w")
            + " ORDER BY r.due_date ASC LIMIT ?","""),
    # 4) due_count
    ("""            " WHERE w.deck_id=? AND r.due_date <= ?", (deck_id, today))""",
     """            " WHERE w.deck_id=? AND r.due_date <= ?" + self._blocked_cond("w"),
            (deck_id, today))"""),
    # 5) new_words（随机）
    ("""            " WHERE w.deck_id=? AND r.word_id IS NULL ORDER BY RANDOM() LIMIT ?",""",
     """            " WHERE w.deck_id=? AND r.word_id IS NULL" + self._blocked_cond("w")
            + " ORDER BY RANDOM() LIMIT ?","""),
    # 6) new_word_pool
    ("""            " WHERE w.deck_id=? AND r.word_id IS NULL", (deck_id,))""",
     """            " WHERE w.deck_id=? AND r.word_id IS NULL" + self._blocked_cond("w"),
            (deck_id,))"""),
    # 7) new_word_count
    ("""            " WHERE w.deck_id=? AND r.word_id IS NULL", (deck_id,))""",
     """            " WHERE w.deck_id=? AND r.word_id IS NULL" + self._blocked_cond("w"),
            (deck_id,))"""),
]

ok = True
for old, new in pairs:
    if old not in text:
        print("[MISS] %r" % old[:60])
        ok = False
        continue
    text = text.replace(old, new, 1)
    print("[OK] patched")
if not ok:
    sys.exit(1)
open(path, "wb").write(text.encode("utf-8-sig" if bom else "utf-8"))
print("[SAVED] db.py")

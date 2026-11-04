# -*- coding: utf-8 -*-
import sys

# 1) decks.py：删除 /vocab/graph 函数（到 /vocab/detail 之前）
p1 = "backend/app/routers/decks.py"
raw = open(p1, "rb").read()
bom = raw.startswith(b"\xef\xbb\xbf")
t = raw.decode("utf-8-sig")
start = t.find('@router.get("/vocab/graph")')
end = t.find('@router.get("/vocab/detail")')
if start >= 0 and end > start:
    t = t[:start] + t[end:]
    open(p1, "wb").write(t.encode("utf-8-sig" if bom else "utf-8"))
    print("[OK] decks.py /vocab/graph 已删除")
else:
    print("[WARN] decks.py graph 未找到: start=%s end=%s" % (start, end))
    sys.exit(1)

# 2) word_affix.py：删除 sibling_words（文件末尾）
p2 = "backend/app/core/word_affix.py"
raw = open(p2, "rb").read()
bom = raw.startswith(b"\xef\xbb\xbf")
t2 = raw.decode("utf-8-sig")
s = t2.find("\ndef sibling_words")
if s >= 0:
    t2 = t2[:s].rstrip() + "\n"
    open(p2, "wb").write(t2.encode("utf-8-sig" if bom else "utf-8"))
    print("[OK] word_affix sibling_words 已删除")
else:
    print("[WARN] sibling_words 未找到")
    sys.exit(1)
print("DONE")

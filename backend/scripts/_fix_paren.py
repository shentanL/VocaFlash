# -*- coding: utf-8 -*-
import sys
path = "backend/app/db.py"
raw = open(path, "rb").read()
bom = raw.startswith(b"\xef\xbb\xbf")
text = raw.decode("utf-8-sig")
old = '''            " WHERE r.collected=1"
            + self._blocked_cond("w")
        last = self._query('''
new = '''            " WHERE r.collected=1"
            + self._blocked_cond("w"))
        last = self._query('''
if old not in text:
    print("[MISS]")
    sys.exit(1)
text = text.replace(old, new, 1)
open(path, "wb").write(text.encode("utf-8-sig" if bom else "utf-8"))
print("[OK] 补全括号")

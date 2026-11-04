# -*- coding: utf-8 -*-
"""补丁：拼写生词本过滤全大写缩写词。"""
import sys
path = 'backend/app/core/study.py'
raw = open(path, 'rb').read()
bom = raw.startswith(b'\xef\xbb\xbf')
text = raw.decode('utf-8-sig')
old = """        pool = self.db.collected_spell_words()
        if not pool:"""
new = """        pool = [w for w in self.db.collected_spell_words()
                if w["word"].isalpha() and not w["word"].isupper()]
        if not pool:"""
if old not in text:
    print("[MISS] anchor not found")
    sys.exit(1)
text = text.replace(old, new, 1)
open(path, 'wb').write(text.encode('utf-8-sig' if bom else 'utf-8'))
print("[OK] acronym filter added")

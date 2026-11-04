# -*- coding: utf-8 -*-
"""补丁：collected_spell_words 按单词去重（保留考频最高/未掌握的那份）。"""
import sys
path = 'backend/app/db.py'
raw = open(path, 'rb').read()
bom = raw.startswith(b'\xef\xbb\xbf')
text = raw.decode('utf-8-sig')
old = """                        "last_practiced": last_map.get(r[0], "")})
        return out"""
new = """                        "last_practiced": last_map.get(r[0], "")})
        # 按单词去重：同一词跨词库存在时，保留考频最高、未掌握、遗忘信号更足的那份
        best: dict[str, dict] = {}
        for item in out:
            k = item["word"].lower()
            cur = best.get(k)
            if cur is None:
                best[k] = item
                continue
            def _score(x: dict) -> tuple:
                return (int(x.get("exam_freq") or 0),
                        -int(x.get("mastered") or 0),
                        int(x.get("lapses") or 0) + int(x.get("consecutive_wrong") or 0),
                        int(x.get("reps") or 0))
            if _score(item) > _score(cur):
                best[k] = item
        return list(best.values())"""
if old not in text:
    print("[MISS] anchor not found")
    sys.exit(1)
text = text.replace(old, new, 1)
open(path, 'wb').write(text.encode('utf-8-sig' if bom else 'utf-8'))
print("[OK] dedup added")

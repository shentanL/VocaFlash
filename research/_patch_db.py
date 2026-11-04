# -*- coding: utf-8 -*-
p = r'backend/app/db.py'
t = open(p, encoding='utf-8').read()
# schema 加 context 列
old = '''  category TEXT DEFAULT '',
  wrong_count INTEGER DEFAULT 1,
  correct_count INTEGER DEFAULT 0,
  mastered INTEGER DEFAULT 0,
  created_at TEXT DEFAULT (datetime('now','localtime')),
  last_wrong_at TEXT DEFAULT ''
);'''
new = '''  category TEXT DEFAULT '',
  context TEXT DEFAULT '',
  wrong_count INTEGER DEFAULT 1,
  correct_count INTEGER DEFAULT 0,
  mastered INTEGER DEFAULT 0,
  created_at TEXT DEFAULT (datetime('now','localtime')),
  last_wrong_at TEXT DEFAULT ''
);'''
assert old in t, "schema block not found"
t = t.replace(old, new)
# 迁移逻辑
old2 = '''        # cartoon_golden 迁移：老库无 cn 列
        gcols = {r[1] for r in self._conn.execute("PRAGMA table_info(cartoon_golden)").fetchall()}
        if "cn" not in gcols:
            self._conn.execute("ALTER TABLE cartoon_golden ADD COLUMN cn TEXT DEFAULT ''")
        self._conn.commit()'''
new2 = '''        # cartoon_golden 迁移：老库无 cn 列
        gcols = {r[1] for r in self._conn.execute("PRAGMA table_info(cartoon_golden)").fetchall()}
        if "cn" not in gcols:
            self._conn.execute("ALTER TABLE cartoon_golden ADD COLUMN cn TEXT DEFAULT ''")
        # wrong_questions 迁移：老库无 context 列（大题干/原文材料）
        wcols = {r[1] for r in self._conn.execute("PRAGMA table_info(wrong_questions)").fetchall()}
        if "context" not in wcols:
            self._conn.execute("ALTER TABLE wrong_questions ADD COLUMN context TEXT DEFAULT ''")
        self._conn.commit()'''
assert old2 in t
t = t.replace(old2, new2)
open(p, 'w', encoding='utf-8').write(t)
print('db patched')

# -*- coding: utf-8 -*-
p = r'backend/app/db.py'
t = open(p, encoding='utf-8').read()
# schema 加 practice_stats（真题作答统计）与 speak_stats（发音挑战统计）
old = '''CREATE TABLE IF NOT EXISTS practice_sessions (
  session_id INTEGER PRIMARY KEY,
  kind TEXT NOT NULL,
  state TEXT NOT NULL,
  updated_at TEXT DEFAULT ''
);
"""
'''
new = '''CREATE TABLE IF NOT EXISTS practice_sessions (
  session_id INTEGER PRIMARY KEY,
  kind TEXT NOT NULL,
  state TEXT NOT NULL,
  updated_at TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS practice_stats (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  qtype TEXT NOT NULL,          -- reading / banked / cloze / saq / translation / writing
  correct INTEGER DEFAULT 0,
  wrong INTEGER DEFAULT 0,
  selfcheck INTEGER DEFAULT 0,  -- 翻译/写作/问答：自评完成次数
  date TEXT DEFAULT (date('now','localtime'))
);
CREATE TABLE IF NOT EXISTS speak_stats (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  date TEXT DEFAULT (date('now','localtime')),
  attempts INTEGER DEFAULT 0
);
"""
'''
assert old in t
t = t.replace(old, new)
# 迁移：老库可能无这些表（CREATE IF NOT EXISTS 已覆盖），无需 ALTER
open(p, 'w', encoding='utf-8').write(t)
print('db schema + practice_stats/speak_stats')

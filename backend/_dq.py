# -*- coding: utf-8 -*-
import sqlite3
conn = sqlite3.connect('vocabflash.db')
rows = conn.execute("SELECT id, deck_id, session_type, started_at, ended_at, new_count, review_count, correct, wrong FROM study_sessions ORDER BY id DESC LIMIT 10").fetchall()
for r in rows:
    print(r)
conn.close()

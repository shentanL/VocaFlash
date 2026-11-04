# -*- coding: utf-8 -*-
import sys, io, sqlite3
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
conn = sqlite3.connect("D:/远程传输/VocaFlash/backend/vocabflash.db")
conn.row_factory = sqlite3.Row
# 音标疑似损坏：去引号斜杠后长度 <= 3（正常音标至少 5+ 字符）
rows = conn.execute("""SELECT w.id, w.word, w.phonetic, d.key FROM words w JOIN decks d ON d.id=w.deck_id
  WHERE LENGTH(TRIM(REPLACE(REPLACE(w.phonetic,'\'',''),'/',''))) <= 3
  ORDER BY w.word LIMIT 200""").fetchall()
print("疑似损坏音标词数(上限200):", len(rows))
for r in rows:
    print(r["key"], "|", r["word"], "|", repr(r["phonetic"]))
conn.close()

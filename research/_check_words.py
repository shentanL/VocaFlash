import sys, io, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
import sqlite3
db = sqlite3.connect(r'backend/vocabflash.db')
cur = db.cursor()
# 词库分层
print('=== decks ===')
for r in cur.execute('SELECT id,key,name,level,total_words FROM decks').fetchall():
    print(r)
print('=== review_state 统计 ===')
print('总记录:', cur.execute('SELECT COUNT(*) FROM review_state').fetchone()[0])
print('mastered:', cur.execute('SELECT COUNT(*) FROM review_state WHERE mastered=1').fetchone()[0])
print('=== grammar_seen ===')
print('总题:', cur.execute('SELECT COUNT(*) FROM grammar_seen').fetchone()[0])
print('总seen:', cur.execute('SELECT SUM(seen) FROM grammar_seen').fetchone()[0])
print('总correct:', cur.execute('SELECT SUM(correct) FROM grammar_seen').fetchone()[0])
print('=== wrong_questions ===')
print('总错题:', cur.execute('SELECT COUNT(*) FROM wrong_questions').fetchone()[0])
print('已掌握:', cur.execute('SELECT COUNT(*) FROM wrong_questions WHERE mastered=1').fetchone()[0])
print('=== daily_stats ===')
for r in cur.execute('SELECT date,new_count,review_count,correct,wrong,study_seconds FROM daily_stats ORDER BY date DESC LIMIT 5').fetchall():
    print(r)
db.close()

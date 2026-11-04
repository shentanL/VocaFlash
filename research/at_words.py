import sqlite3, re
c = sqlite3.connect("backend/app/data/cartoon_lines.db")
rows = c.execute("SELECT start_time, line FROM cartoon_lines WHERE video_key='adventure_time/AT_S01E01' AND start_time BETWEEN 200 AND 640 ORDER BY start_time").fetchall()
for st, line in rows[:24]:
    print(f"{st:6.1f} | {line[:70]}")
# 词频
from collections import Counter
words = Counter()
for st, line in rows:
    for w in re.findall(r"[A-Za-z']+", line.lower()):
        words[w] += 1
print("top words:", words.most_common(12))

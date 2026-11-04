import sqlite3
c = sqlite3.connect("backend/app/data/cartoon_lines.db")
# 表结构
cols = c.execute("PRAGMA table_info(cartoon_lines)").fetchall()
print("columns:", [x[1] for x in cols])
# 带 video 的行 line 真实性
print("\n-- with video_key, sample lines --")
for r in c.execute("SELECT show, line, video_key, start_time, end_time FROM cartoon_lines WHERE video_key IS NOT NULL AND video_key != '' LIMIT 6"):
    print("  line=", repr(r[1][:70]), "| key=", r[2])
# 辛普森样例
print("\n-- Simpsons sample --")
for r in c.execute("SELECT season, episode, line FROM cartoon_lines WHERE show='The Simpsons' AND line LIKE '%hello%' LIMIT 4"):
    print("  S%sE%s:" % (r[0], r[1]), repr(r[2][:80]))
# adventure_time 行总数与 line 非占位
n_all = c.execute("SELECT COUNT(*) FROM cartoon_lines WHERE show LIKE 'adventure%'").fetchone()[0]
n_real = c.execute("SELECT COUNT(*) FROM cartoon_lines WHERE show LIKE 'adventure%' AND line NOT LIKE '%/%'").fetchone()[0]
print(f"\nadventure lines: {n_all}, line-without-slash: {n_real}")

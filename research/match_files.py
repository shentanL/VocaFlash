import sqlite3, os
c = sqlite3.connect("backend/app/data/cartoon_lines.db")
print("-- DB rows key=adventure_time/AT_S01E01 start 205-215 --")
for r in c.execute("SELECT start_time, end_time, line FROM cartoon_lines WHERE video_key='adventure_time/AT_S01E01' AND start_time BETWEEN 205 AND 215 LIMIT 8"):
    f = f"media_audio/adventure_time_AT_S01E01_{int(r[0])}-{int(r[1])}.mp3"
    print(f"  {r[0]}-{r[1]} exists={os.path.exists('backend/'+f)} | {r[2][:50]}")
print("\n-- search pizza 的 video 行 --")
for r in c.execute("SELECT video_key, start_time, end_time, line FROM cartoon_lines WHERE line LIKE '%pizza%' AND video_key IS NOT NULL AND video_key != '' LIMIT 10"):
    safe = r[0].replace("/","_").replace(" ","_")
    f = f"media_audio/{safe}_{int(r[1])}-{int(r[2])}.mp3"
    print(f"  key={r[0]} {r[1]}-{r[2]} exists={os.path.exists('backend/'+f)} | {r[3][:40]}")

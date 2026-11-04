import sqlite3, json
c = sqlite3.connect("backend/app/data/cartoon_lines.db")
r = c.execute("SELECT show, season, episode, title, line, video_key, start_time, end_time FROM cartoon_lines WHERE video_key IS NOT NULL AND video_key != '' LIMIT 3").fetchall()
for x in r:
    print(json.dumps({"show": x[0], "se": f"S{x[1]}E{x[2]}", "title": x[3], "line": x[5][:80], "video_key": x[5], "start": x[6], "end": x[7]}))
# media_clips 文件样例
import os
for f in list(os.listdir("backend/media_clips"))[:5]:
    print("clip:", f)
for f in list(os.listdir("backend/media_audio"))[:5]:
    print("audio:", f)

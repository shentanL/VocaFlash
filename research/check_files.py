import sqlite3, os
c = sqlite3.connect("backend/app/data/cartoon_lines.db")
rows = c.execute("SELECT video_key, start_time, end_time, line FROM cartoon_lines WHERE video_key IS NOT NULL AND video_key != '' LIMIT 6").fetchall()
for key, st, en, line in rows:
    safe = key.replace("/", "_").replace(" ", "_")
    dur = min(en - st, 12)
    if dur < 1: dur = 3
    a = f"media_audio/{safe}_{int(st)}-{int(st + dur)}.mp3"
    v = f"media_clips/{safe}_{int(st)}-{int(st + dur)}.mp4"
    print(f"{a} exists={os.path.exists('backend/'+a)} | {v} exists={os.path.exists('backend/'+v)} | {line[:50]}")

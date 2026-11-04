import sqlite3, os
from pathlib import Path
db = Path("backend/app/data/cartoon_lines.db")
if not db.exists():
    print("DB MISSING"); raise SystemExit
c = sqlite3.connect(db)
total = c.execute("SELECT COUNT(*) FROM cartoon_lines").fetchone()[0]
with_video = c.execute("SELECT COUNT(*) FROM cartoon_lines WHERE video_key IS NOT NULL AND video_key != ''").fetchone()[0]
shows = c.execute("SELECT show, COUNT(*) FROM cartoon_lines GROUP BY show ORDER BY 2 DESC").fetchall()
print(f"total lines: {total}, with video_key: {with_video} ({with_video/total*100:.1f}%)")
for s, n in shows: print(f"  {s}: {n}")
# 词库 example_video 覆盖率
wdb = "backend/vocabflash.db"
if os.path.exists(wdb):
    w = sqlite3.connect(wdb)
    tv = w.execute("SELECT COUNT(*) FROM words WHERE example_video IS NOT NULL AND example_video != ''").fetchone()[0]
    tw = w.execute("SELECT COUNT(*) FROM words").fetchone()[0]
    print(f"vocab example_video: {tv}/{tw} ({tv/tw*100:.2f}%)")
# 资产目录
for d in ["backend/media_clips", "backend/media_audio", "backend/cartoon_videos"]:
    p = Path(d)
    if p.exists():
        files = list(p.iterdir())
        n = sum(1 for f in files if f.is_file())
        size = sum(f.stat().st_size for f in files if f.is_file())/1e6
        print(f"{d}: {n} files, {size:.1f} MB")
    else:
        print(f"{d}: MISSING")

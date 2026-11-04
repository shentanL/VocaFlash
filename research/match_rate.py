import sqlite3, os, re
c = sqlite3.connect("backend/app/data/cartoon_lines.db")
# media_clips 中 adventure_time_AT_S01E01 的文件 start 集合
files = os.listdir("backend/media_clips")
starts = set()
for f in files:
    m = re.match(r"adventure_time_AT_S01E01_(\d+)-\d+\.mp4$", f)
    if m: starts.add(int(m.group(1)))
print("clip start seconds:", sorted(starts))
# DB 中该 key 行数 + 可容错匹配数（gap<=8）
rows = c.execute("SELECT start_time FROM cartoon_lines WHERE video_key='adventure_time/AT_S01E01'").fetchall()
total = len(rows)
matched = sum(1 for (st,) in rows if any(abs(st - s) <= 8 for s in starts))
print(f"DB rows key=AT_S01E01: {total}, within 8s of a clip: {matched}")
# 全库 video 行 vs 文件匹配率
allv = c.execute("SELECT video_key, start_time FROM cartoon_lines WHERE video_key IS NOT NULL AND video_key != ''").fetchall()
files2 = os.listdir("backend/media_clips")
key_starts = {}
for f in files2:
    m = re.match(r"(.+)_(\d+)-\d+\.mp4$", f)
    if m: key_starts.setdefault(m.group(1), set()).add(int(m.group(2)))
cnt = 0
for key, st in allv:
    safe = key.replace("/", "_").replace(" ", "_")
    if safe in key_starts and any(abs(st - s) <= 8 for s in key_starts[safe]):
        cnt += 1
print(f"all video rows: {len(allv)}, matchable: {cnt}")

import sqlite3, os, re
c = sqlite3.connect("backend/app/data/cartoon_lines.db")
# 库中带 video 行的时间范围
r = c.execute("SELECT MIN(start_time), MAX(start_time), MIN(end_time), MAX(end_time), COUNT(*) FROM cartoon_lines WHERE video_key IS NOT NULL AND video_key != ''").fetchone()
print("db video rows start range:", r)
# media_clips 文件名样例 + 模式
files = [f for f in os.listdir("backend/media_clips") if f.endswith(".mp4")]
print("clip files:", len(files))
for f in files[:8]: print("  ", f)
# 提取文件名里的数字对
pairs = set()
for f in files:
    m = re.findall(r"_(\d+)-(\d+)\.mp4$", f)
    if m: pairs.add((int(m[0][0]), int(m[0][1])))
if pairs:
    ps = sorted(pairs)
    print("num pairs sample:", ps[:6], "range:", min(p[0] for p in ps), "-", max(p[1] for p in ps))
# 有没有 video_key 含时间戳的行？看 video_key 分布
print("distinct video_key:", c.execute("SELECT COUNT(DISTINCT video_key) FROM cartoon_lines WHERE video_key IS NOT NULL AND video_key != ''").fetchone()[0])
for k in c.execute("SELECT DISTINCT video_key FROM cartoon_lines WHERE video_key IS NOT NULL AND video_key != '' LIMIT 10"):
    print("  key:", k[0])

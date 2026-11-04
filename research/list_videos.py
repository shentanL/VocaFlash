import os
from pathlib import Path
root = Path("backend/cartoon_videos")
if not root.exists():
    print("no cartoon_videos"); raise SystemExit
from collections import defaultdict
shows = defaultdict(list)
total = 0; total_size = 0
for p in sorted(root.rglob("*")):
    if p.is_file() and p.suffix.lower() in (".mp4",".mkv",".avi",".mov",".webm"):
        rel = p.relative_to(root)
        show = rel.parts[0] if len(rel.parts) > 1 else "."
        shows[show].append(rel)
        total += 1; total_size += p.stat().st_size
for show, files in shows.items():
    eps = len(files)
    print(f"{show}: {eps} 集")
print(f"TOTAL: {total} 集, {total_size/1e9:.1f} GB")
# 抽样前几集完整路径
for k in list(shows.keys())[:5]:
    print("  sample:", shows[k][0], "|", shows[k][1] if len(shows[k])>1 else "")

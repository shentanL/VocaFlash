import os
from pathlib import Path
root = Path("backend/cartoon_videos")
for show_dir in sorted([d for d in root.iterdir() if d.is_dir()]):
    files = [p.name for p in sorted(show_dir.rglob("*")) if p.is_file() and p.suffix.lower() in (".mp4",".mkv")]
    sp = [f for f in files if "SP" in f.upper() or "SPECIAL" in f.upper() or "EXTRA" in f.upper()]
    no_se = [f for f in files if not __import__("re").search(r"[Ss]\d{1,2}[_ .-]?[Ee]\d{1,2}", f) and f not in sp]
    print(f"{show_dir.name}: {len(files)} 集 | SP/特殊: {len(sp)} {sp[:6]} | 无SxEx: {no_se[:5]}")

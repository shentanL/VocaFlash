import io
# 1) core: list_shows
p = "backend/app/core/cartoon.py"
s = io.open(p, encoding="utf-8").read()
anchor = "    def random_line(self, with_video_only: bool = False) -> Optional[dict]:"
fn = '''    def list_shows(self) -> list[dict]:
        """扫描 cartoon_videos/ 全部剧集 → 按剧分组排序（整集观看用）。"""
        shows: dict[str, list[dict]] = {}
        if not _VIDEO_DIR.exists():
            return []
        for p in sorted(_VIDEO_DIR.rglob("*")):
            if not p.is_file() or p.suffix.lower() not in (".mp4", ".mkv", ".avi", ".mov", ".webm"):
                continue
            rel = p.relative_to(_VIDEO_DIR)
            show = rel.parts[0] if len(rel.parts) > 1 else "."
            shows.setdefault(show, []).append({
                "title": rel.as_posix(),
                "url": "cartoon_videos/" + rel.as_posix(),
                "size_mb": round(p.stat().st_size / 1048576, 1),
            })
        out = []
        for show in sorted(shows):
            eps = shows[show]
            # 集数排序：按文件名里的 SxxEyy 数字排
            def _key(e):
                import re
                m = re.findall(r"[Ss]?(\\d{1,2})[_ .-]?[Ee]?(\\d{0,2})", e["title"])
                nums = [int(x) for x in m[0]] if m else [0, 0]
                return nums
            eps.sort(key=_key)
            out.append({"show": show, "count": len(eps), "episodes": eps})
        return out

'''
assert anchor in s
s = s.replace(anchor, fn + anchor, 1)
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("core list_shows OK")

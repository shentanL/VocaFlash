import io
p = "backend/app/core/cartoon.py"
s = io.open(p, encoding="utf-8").read()

# 1) _nearest_media helper（在 has_audio 前插入）
anchor = "    def has_audio(self, video_key: str, start: float, end: float) -> bool:"
helper = '''    def _nearest_media(self, video_key: str, start: float, ext: str,
                      max_gap: float = 8) -> Optional[Path]:
        """该 key 下离 start 最近的已生成片段文件（容错：历史片段时间戳与库有偏差）。"""
        safe = video_key.replace("/", "_").replace(" ", "_")
        d = _CLIP_DIR if ext == "mp4" else _AUDIO_DIR
        best = None
        best_gap = max_gap
        try:
            for f in d.glob(f"{safe}_*.{ext}"):
                m = re.match(rf"{re.escape(safe)}_(\\d+)-\\d+\\.{ext}$", f.name)
                if m:
                    gap = abs(int(m.group(1)) - float(start))
                    if gap <= best_gap:
                        best_gap = gap
                        best = f
        except OSError:
            return None
        return best

'''
assert anchor in s
s = s.replace(anchor, helper + anchor, 1)

# 2) has_audio 容错
old = '''        name, _ = self._candidate(video_key, start, end, "mp3")
        return (_AUDIO_DIR / name).exists()'''
new = '''        name, _ = self._candidate(video_key, start, end, "mp3")
        if (_AUDIO_DIR / name).exists():
            return True
        return (self._nearest_media(video_key, start, "mp3") is not None
                or self._nearest_media(video_key, start, "mp4") is not None)'''
assert old in s
s = s.replace(old, new, 1)

# 3) audio_clip 容错：精确 → 最近 → 截取
old2 = '''        if out.exists():
            return f"media_audio/{out.name}"
        videos = self.video_files()
        src = videos.get(video_key)
        if not src:
            return None
        _AUDIO_DIR.mkdir(exist_ok=True)'''
new2 = '''        if out.exists():
            return f"media_audio/{out.name}"
        near = self._nearest_media(video_key, start, "mp3")
        if near is not None:
            return f"media_audio/{near.name}"
        videos = self.video_files()
        src = videos.get(video_key)
        if not src:
            return None
        _AUDIO_DIR.mkdir(exist_ok=True)'''
assert old2 in s, "audio_clip anchor"
s = s.replace(old2, new2, 1)

# 4) clip 容错：精确 → 最近 → 截取
old3 = '''        if out.exists():
            return f"media_clips/{out.name}"
        videos = self.video_files()
        src = videos.get(video_key)
        if not src:
            return None
        _CLIP_DIR.mkdir(exist_ok=True)'''
new3 = '''        if out.exists():
            return f"media_clips/{out.name}"
        near = self._nearest_media(video_key, start, "mp4")
        if near is not None:
            return f"media_clips/{near.name}"
        videos = self.video_files()
        src = videos.get(video_key)
        if not src:
            return None
        _CLIP_DIR.mkdir(exist_ok=True)'''
assert old3 in s, "clip anchor"
s = s.replace(old3, new3, 1)

io.open(p, "w", encoding="utf-8", newline="").write(s)
print("cartoon.py fuzzy-match patched")

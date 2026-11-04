import io
p = "backend/app/core/cartoon.py"
s = io.open(p, encoding="utf-8").read()

# 1) audio_clip：先查已存在预生成文件（不依赖源视频），再回退截取
old = '''    def audio_clip(self, video_key: str, start: float, end: float) -> Optional[str]:
        """按时间戳截取音频片段（ffmpeg -vn，mp3，带缓存）→ 相对 URL。

        与 clip 同源：精准对应台词时间戳（例句播放用音频，加载更快更轻）。
        """
        videos = self.video_files()
        src = videos.get(video_key)
        if not src:
            return None
        dur = min(end - start, _CLIP_SECS)
        if dur < 1:
            dur = 3
        _AUDIO_DIR.mkdir(exist_ok=True)
        safe = video_key.replace("/", "_").replace(" ", "_")
        out = _AUDIO_DIR / f"{safe}_{int(start)}-{int(start + dur)}.mp3"
        if out.exists():
            return f"media_audio/{out.name}"
        try:
            subprocess.run('''
new = '''    def _candidate(self, video_key: str, start: float, end: float, ext: str):
        """候选预生成片段文件名（与历史 clip 命名一致）。"""
        dur = min(end - start, _CLIP_SECS)
        if dur < 1:
            dur = 3
        safe = video_key.replace("/", "_").replace(" ", "_")
        return f"{safe}_{int(start)}-{int(start + dur)}.{ext}", dur

    def audio_clip(self, video_key: str, start: float, end: float) -> Optional[str]:
        """台词 → 音频片段（mp3）。优先返回已预生成文件，缺失时用源视频 ffmpeg 截取。

        与 clip 同源：精准对应台词时间戳（例句播放用音频，加载更快更轻）。
        """
        name, dur = self._candidate(video_key, start, end, "mp3")
        out = _AUDIO_DIR / name
        if out.exists():
            return f"media_audio/{out.name}"
        videos = self.video_files()
        src = videos.get(video_key)
        if not src:
            return None
        _AUDIO_DIR.mkdir(exist_ok=True)
        try:
            subprocess.run('''
assert old in s, "audio_clip anchor not found"
s = s.replace(old, new, 1)

# 2) clip：同理先查已存在文件
old2 = '''        videos = self.video_files()
        src = videos.get(video_key)
        if not src:
            return None
        dur = min(end - start, _CLIP_SECS)
        if dur < 1:
            dur = 3
        _CLIP_DIR.mkdir(exist_ok=True)
        # key 含 "/" 或空格（如 "Phineas and Ferb/S01E01-E02"）→ 文件名安全化
        safe = video_key.replace("/", "_").replace(" ", "_")
        out = _CLIP_DIR / f"{safe}_{int(start)}-{int(start + dur)}.mp4"
        if out.exists():
            return f"media_clips/{out.name}"
        try:'''
new2 = '''        name, dur = self._candidate(video_key, start, end, "mp4")
        out = _CLIP_DIR / name
        if out.exists():
            return f"media_clips/{out.name}"
        videos = self.video_files()
        src = videos.get(video_key)
        if not src:
            return None
        _CLIP_DIR.mkdir(exist_ok=True)
        try:'''
assert old2 in s, "clip anchor not found"
s = s.replace(old2, new2, 1)

io.open(p, "w", encoding="utf-8", newline="").write(s)
print("cartoon.py patched")

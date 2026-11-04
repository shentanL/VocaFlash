import io
p = "backend/app/core/cartoon.py"
s = io.open(p, encoding="utf-8").read()

# 1) 加 has_audio 方法（在 random_line 前）
anchor = "    def random_line(self, with_video_only: bool = False) -> Optional[dict]:"
fn = '''    def has_audio(self, video_key: str, start: float, end: float) -> bool:
        """该台词是否有已生成的音频片段文件（不触发截取）。"""
        if not video_key or start is None or end is None:
            return False
        name, _ = self._candidate(video_key, start, end, "mp3")
        return (_AUDIO_DIR / name).exists()

'''
assert anchor in s
s = s.replace(anchor, fn + anchor, 1)

# 2) search 结果加 has_audio
old = '''            out.append({"show": r[0], "season": r[1], "episode": r[2],
                        "title": r[3], "year": r[4], "line": r[5], "score": score,
                        "video_key": r[6], "start_time": r[7], "end_time": r[8]})'''
new = '''            out.append({"show": r[0], "season": r[1], "episode": r[2],
                        "title": r[3], "year": r[4], "line": r[5], "score": score,
                        "video_key": r[6], "start_time": r[7], "end_time": r[8],
                        "has_audio": self.has_audio(r[6], r[7], r[8]) if r[6] else False})'''
assert old in s
s = s.replace(old, new, 1)
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("cartoon.py has_audio OK")

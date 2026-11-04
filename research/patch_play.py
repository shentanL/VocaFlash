import io
p = "backend/frontend/assets/cartoon.js"
s = io.open(p, encoding="utf-8").read()
old = '''  async function playClip(it) {
    const key = it.video_key, st = it.start_time, en = it.end_time;
    try {
      const a = await apiGet("/api/cartoon/audio?key=" + encodeURIComponent(key) + "&start=" + st + "&end=" + en);
      showPlayer(API + a.url, it.line, srcLabel(it));
      sfx.play("tap");
    } catch (e) {
      try {
        const v = await apiGet("/api/cartoon/clip?key=" + encodeURIComponent(key) + "&start=" + st + "&end=" + en);
        showPlayer(API + v.url, it.line, srcLabel(it), true);
      } catch (e2) { toast("该片段暂时无法播放，试试跟读", "err"); }
    }
  }'''
new = '''  async function playClip(it) {
    const key = it.video_key, st = it.start_time, en = it.end_time;
    // 视频片段优先（画面更有代入感），无视频再回退音频
    try {
      const v = await apiGet("/api/cartoon/clip?key=" + encodeURIComponent(key) + "&start=" + st + "&end=" + en);
      showPlayer(API + v.url, it.line, srcLabel(it), true);
      sfx.play("tap");
    } catch (e) {
      try {
        const a = await apiGet("/api/cartoon/audio?key=" + encodeURIComponent(key) + "&start=" + st + "&end=" + en);
        showPlayer(API + a.url, it.line, srcLabel(it));
        sfx.play("tap");
      } catch (e2) { toast("该片段暂时无法播放，试试跟读", "err"); }
    }
  }'''
assert old in s
s = s.replace(old, new, 1)
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("playClip video-first OK")

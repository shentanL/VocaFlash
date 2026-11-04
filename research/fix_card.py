import io
p = "backend/frontend/assets/cartoon.js"
s = io.open(p, encoding="utf-8").read()
old = "    const hasVideo = !!(it.video_key && it.start_time != null && it.end_time != null);"
new = "    const hasVideo = !!(it.has_audio && it.video_key && it.start_time != null && it.end_time != null);"
assert old in s
s = s.replace(old, new, 1)
# 播放按钮文字更明确
old2 = 'return \'<div class="card wrong-card mt14 card-enter" data-i="\' + i + \'">\''
new2 = 'return \'<div class="card wrong-card mt14 card-enter" data-i="\' + i + \'">\''
assert old2 in s  # 保留
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("cartoon.js has_audio OK")

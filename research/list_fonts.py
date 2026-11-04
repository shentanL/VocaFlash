# 检测 woff2 字体名（读 name 表太复杂，改用字节签名+大小对比）
import os
for f in sorted(os.listdir("research/duolingo/fonts")):
    p = os.path.join("research/duolingo/fonts", f)
    print(f, os.path.getsize(p))

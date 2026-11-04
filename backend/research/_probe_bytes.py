# -*- coding: utf-8 -*-
import urllib.request, sys
sys.stdout.reconfigure(encoding="utf-8")
d = urllib.request.urlopen("http://127.0.0.1:8300/static/assets/tutorials.js?v=20260818g").read()
lines = d.decode("utf-8").split("\n")
# 行 793 的原始字节
ln = lines[792]
print("line793:", repr(ln))
print("bytes around hlEn:", ln.encode("utf-8")[ln.encode("utf-8").find(b"hlEn")-4:ln.encode("utf-8").find(b"hlEn")+12])
# 行 262
ln2 = lines[261]
print("line262:", repr(ln2[:80]))
# 检查全文件 hlEn 出现次数（区分定义/调用）
print("count hlEn:", d.decode("utf-8").count("hlEn"))

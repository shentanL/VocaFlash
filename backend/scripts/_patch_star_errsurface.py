# -*- coding: utf-8 -*-
import sys
path = "backend/frontend/star.html"
raw = open(path, "rb").read()
bom = raw.startswith(b"\xef\xbb\xbf")
text = raw.decode("utf-8-sig")
old = """<script src="/static/assets/star.js?v=20260830e"></script>
</body>"""
new = """<script src="/static/assets/star.js?v=20260830e"></script>
<script>
  // 可见报错提示：任何 JS 错误都显示在标题区，避免"一片黑"无从下手
  window.addEventListener("error", function (e) {
    var el = document.getElementById("starMeta");
    if (el) el.textContent = "页面出错了：" + (e.message || e.type || "未知错误") + " · 试试 Ctrl+F5 强刷";
  });
  window.addEventListener("unhandledrejection", function (e) {
    var el = document.getElementById("starMeta");
    if (el && e.reason) el.textContent = "加载出错了：" + (e.reason.message || String(e.reason));
  });
</script>
</body>"""
if old not in text:
    print("[MISS]")
    sys.exit(1)
text = text.replace(old, new, 1)
open(path, "wb").write(text.encode("utf-8-sig" if bom else "utf-8"))
print("[OK] error surface added")

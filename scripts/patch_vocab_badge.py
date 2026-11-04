# -*- coding: utf-8 -*-
"""vocab.js: freq=0 显示教材级徽章 + 更新说明条"""
import io, sys
sys.stdout.reconfigure(encoding="utf-8")
p = r"backend/frontend/assets/vocab.js"
src = io.open(p, encoding="utf-8").read()

# 1) 徽章：freq>0 -> 真题×N；freq=0 -> 教材级
old_badge = """+ (w.freq ? '<span style="margin-left:8px;font-size:11px;font-weight:700;color:#4f8cff;background:rgba(79,140,255,.12);padding:2px 9px;border-radius:999px;vertical-align:middle;white-space:nowrap" title="该词形在浙江专升本真题中出现的总次数">真题×' + w.freq + '</span>' : '')"""
new_badge = """+ (w.freq ? '<span style="margin-left:8px;font-size:11px;font-weight:700;color:#4f8cff;background:rgba(79,140,255,.12);padding:2px 9px;border-radius:999px;vertical-align:middle;white-space:nowrap" title="该词形在浙江专升本真题中出现的总次数">真题×' + w.freq + '</span>' : '<span style="margin-left:8px;font-size:11px;font-weight:700;color:#b8860b;background:rgba(232,168,56,.14);padding:2px 9px;border-radius:999px;vertical-align:middle;white-space:nowrap" title="在浙江考纲词库内，真题暂未出现，教材必背">教材级</span>')"""

# 2) 说明条文案
old_banner = "✅ 本表全部经过浙江专升本真题实测：卡片上的 “真题 × N” = 该词形在浙江历年真题中出现的总次数，数字越大越优先背。选词填空(15选10)考的就是这些变形。"
new_banner = "✅ 每张卡都有依据：卡片上的 “真题 × N” = 该词形在浙江历年真题中出现的总次数，数字越大越优先背；标 “教材级” 的真题暂未出现，但在浙江考纲词库内，照样要背。选词填空(15选10)考的就是这些变形。"

c1 = src.count(old_badge)
c2 = src.count(old_banner)
print("badge anchor:", c1, " banner anchor:", c2)
assert c1 == 1, "badge anchor not unique"
assert c2 == 1, "banner anchor not unique"
src = src.replace(old_badge, new_badge).replace(old_banner, new_banner)
io.open(p, "w", encoding="utf-8", newline="").write(src)
print("patch ok")

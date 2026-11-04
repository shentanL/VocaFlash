import re, html
s = open("research/bing_duo.html", encoding="utf-8", errors="ignore").read()
t = re.sub(r"<script[\s\S]*?</script>", "", s)
t = re.sub(r"<style[\s\S]*?</style>", "", t)
t = re.sub(r"<[^>]+>", " ", t)
t = html.unescape(t)
t = re.sub(r"\s+", " ", t)
hits = [m for m in re.findall(r"[^.]*?(58cc02|1cb0f6|ffc800|ff4b4b|ce82ff)[^.]*?\.", t, re.I)][:8]
for h in hits: print("-", h.strip()[:160])
print("len:", len(t))

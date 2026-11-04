import re, html
s = open("research/bing_path.html", encoding="utf-8", errors="ignore").read()
t = re.sub(r"<script[\s\S]*?</script>", "", s); t = re.sub(r"<style[\s\S]*?</style>", "", t)
t = re.sub(r"<[^>]+>", " ", t); t = html.unescape(t); t = re.sub(r"\s+", " ", t)
for m in re.findall(r"[^.]*?(learning path|lesson|unit|path)[^.]*?\.", t, re.I)[:10]:
    print("-", m.strip()[:180])

import io, re, glob
allcss = ""
for f in glob.glob("research/duolingo/css/*.css"):
    allcss += io.open(f, encoding="utf-8", errors="ignore").read() + "\n"
out = []
# 1) --color-* 定义（可能带 --color- 前缀定义块）
defs = re.findall(r"--color-([a-z0-9-]+)\s*:\s*([0-9,\s]+)", allcss)
seen = {}
for k, v in defs:
    seen.setdefault(k, v.strip())
out.append("=== COLOR TOKENS (%d) ===" % len(seen))
for k, v in sorted(seen.items()):
    out.append(f"  --color-{k} = rgb({v})")
# 2) duolingo-sans 字体引用
fonts = re.findall(r"(?:src:\s*url\(([^)]+)\)[^}]*font-family:\s*['\"]?duolingo-sans|font-family:\s*['\"]?duolingo-sans[^}]*src:\s*url\(([^)]+)\))", allcss)
out.append("\n=== FONT SRC (duolingo-sans) ===")
for a, b in fonts:
    out.append("  " + (a or b))
# 3) @font-face 全量
ffs = re.findall(r"@font-face\s*{[^}]+}", allcss)
out.append("\n=== @font-face (%d) ===" % len(ffs))
for f in ffs[:30]:
    out.append("  " + re.sub(r"\s+", " ", f)[:200])
# 4) 所有 url( 资源
urls = sorted(set(re.findall(r"url\(([^)]+)\)", allcss)))
out.append("\n=== CSS URL ASSETS (%d) ===" % len(urls))
for u in urls[:40]:
    out.append("  " + u[:150])
io.open("research/duolingo/parsed/tokens2.txt", "w", encoding="utf-8").write("\n".join(out))
print("\n".join(out[:120]))

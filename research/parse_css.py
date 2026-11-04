import io, re, glob, os
os.makedirs("research/duolingo/parsed", exist_ok=True)
# 合并全部 css
allcss = ""
for f in glob.glob("research/duolingo/css/*.css"):
    allcss += io.open(f, encoding="utf-8", errors="ignore").read() + "\n"
out = []
# 1) @font-face 字体
fonts = re.findall(r"@font-face\s*{[^}]+}", allcss)
out.append("=== FONTS (%d) ===" % len(fonts))
for f in fonts[:20]:
    fam = re.search(r"font-family:\s*['\"]?([^;'\"]+)", f)
    src = re.search(r"url\(([^)]+)\)", f)
    wght = re.search(r"font-weight:\s*([^;]+)", f)
    out.append(f"  {fam.group(1) if fam else '?'} | {wght.group(1) if wght else '?'} | {src.group(1) if src else '?'}")
# 2) :root 变量
roots = re.findall(r":root\s*{[^}]+}", allcss)
out.append("\n=== :root TOKENS ===")
for r in roots:
    for m in re.findall(r"(--[a-zA-Z0-9-]+)\s*:\s*([^;]+);", r):
        out.append(f"  {m[0].strip()} = {m[1].strip()}")
# 3) 常用组件类
out.append("\n=== KEY CLASSES ===")
for cls in [r"\._1azrn2", r"\._1u0z9f", r"\._1t4nh3", r"\._1yrbf6", r"\._1qfr7w", r"\._34rxj4", r"\._2rkgt"]:
    pass
# 4) 主色引用统计
colors = re.findall(r"#[0-9a-fA-F]{3,8}\b", allcss)
from collections import Counter
cnt = Counter(c.upper() for c in colors)
out.append("\n=== TOP COLORS ===")
for c, n in cnt.most_common(25):
    out.append(f"  {c} x{n}")
io.open("research/duolingo/parsed/tokens.txt", "w", encoding="utf-8").write("\n".join(out))
print("\n".join(out[:90]))

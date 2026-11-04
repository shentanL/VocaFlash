import io, os, re
d = "research/duolingo/owls"
for f in sorted(os.listdir(d)):
    if not f.endswith(".svg"): continue
    s = io.open(os.path.join(d, f), encoding="utf-8", errors="ignore").read()
    w = re.search(r'width="([\d.]+)"', s)
    h = re.search(r'height="([\d.]+)"', s)
    # 提取 fill 主色
    fills = re.findall(r'fill="#([0-9a-fA-F]{6})"', s)
    print(f"{f[:12]}.. {w.group(1) if w else '?'}x{h.group(1) if h else '?'} len={len(s)} fills={fills[:5]}")

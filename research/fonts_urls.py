import re, os
for name in ["baloo2", "nunito"]:
    css = open(f"research/{name}.css", encoding="utf-8").read()
    # 只取 latin 子集块
    blocks = re.findall(r"/\*\s*latin\s*\*/\s*@font-face\s*{[^}]+}", css)
    for b in blocks:
        wght = re.search(r"font-weight:\s*(\d+)", b).group(1)
        url = re.search(r"url\((https://[^)]+\.woff2)\)", b).group(1)
        print(f"{name}-{wght}.woff2 {url}")

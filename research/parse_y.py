import json
d = json.load(open("research/duolingo/parsed/runtime_colors.json", encoding="utf-8"))
# 找黄色系 (255, 200, 0) 或接近
for k, v in d.items():
    if "200" in v or "255, 200" in v or "canary" in k or "yellow" in k:
        print(f"  {k} = {v}")
print("--- 浅绿/绿 hover 系 ---")
for k, v in d.items():
    if "tree" in k or "frog" in k:
        print(f"  {k} = {v}")

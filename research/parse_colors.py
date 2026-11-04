import json
d = json.load(open("research/duolingo/parsed/runtime_colors.json", encoding="utf-8"))
keys = ["snow","snow-always-light","swan","hare","wolf","eel","polar","beetle","black-text","gray-text",
        "tree-frog","tree-frog-always-light","tree-frog-deep","macaw","macaw-always-light","cardinal","canary","humpback","dragon","narwhal","iguana","otter","fox","jaguar","giraffe","peacock","rhino"]
out = []
for k in keys:
    for name, v in d.items():
        if name == "--color-" + k or name.endswith("--color-" + k) or name == k:
            out.append(f"  {name} = {v}")
print("=== KEY COLORS ===")
print("\n".join(out[:60]) if out else "no direct match, showing sample:")
if not out:
    for i, (k, v) in enumerate(d.items()):
        if i < 60: print(f"  {k} = {v}")

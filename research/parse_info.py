import json
d = json.load(open("research/duolingo/info.json", encoding="utf-8"))
print("TITLE:", d["title"])
print("H1:", d["h1"])
print("H2:", d["h2"])
print("CSS:", d["cssLinks"])
print("COLORS:", d["colors"])
print("--- bodyText ---")
print(d["bodyText"])

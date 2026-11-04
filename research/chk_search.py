import json, urllib.request
q = urllib.request.quote("pizza")
d = json.load(urllib.request.urlopen(f"http://127.0.0.1:8300/api/cartoon/search?q={q}&limit=10"))
n = 0
for it in d["results"]:
    if it.get("has_audio"):
        n += 1
        print("HAS-AUDIO:", it["line"][:50], "| key=", it["video_key"], it["start_time"], "-", it["end_time"])
print("total with audio:", n, "/", len(d["results"]))

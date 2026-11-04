import json, urllib.request
for q in ["zombies", "royal promise", "candy", "prank"]:
    d = json.load(urllib.request.urlopen(f"http://127.0.0.1:8300/api/cartoon/search?q={urllib.request.quote(q)}&limit=5"))
    ha = [it for it in d["results"] if it.get("has_audio")]
    print(f"[{q}] results={len(d['results'])} has_audio={len(ha)}")
    for it in ha[:2]:
        print("   ", it["line"][:50], "|", it["video_key"], round(it["start_time"],1), "-", round(it["end_time"],1))

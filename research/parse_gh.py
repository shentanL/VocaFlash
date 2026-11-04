import json
for f in ["research/gh_flashcard.json", "research/gh_adhd.json"]:
    d = json.load(open(f, encoding="utf-8"))
    print("="*20, f)
    for it in d.get("items", [])[:12]:
        print(f'{it["stargazers_count"]:>6}  {it["full_name"]:<44} {(it["description"] or "")[:80]}')

import os, re
from collections import Counter
files = os.listdir("backend/media_audio")
pre = Counter()
for f in files:
    m = re.match(r"(.+)_\d+-\d+\.mp3$", f)
    if m: pre[m.group(1)] += 1
for k, v in pre.most_common(15):
    print(f"{v:>5}  {k}")
print("total audio files:", len(files))

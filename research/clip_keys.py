import os, re
from collections import Counter
files = os.listdir("backend/media_clips")
pre = Counter()
for f in files:
    m = re.match(r"(.+)_\d+-\d+\.mp4$", f)
    if m: pre[m.group(1)] += 1
for k, v in pre.most_common(12):
    print(f"{v:>5}  {k}")
print("total clip files:", len(files))
# adventure_time_AT_S01E01 时间戳范围
ats = [f for f in files if f.startswith("adventure_time_AT_S01E01_")]
nums = []
for f in ats:
    m = re.search(r"_(\d+)-(\d+)\.mp4$", f)
    if m: nums.append((int(m.group(1)), int(m.group(2))))
if nums:
    print("adventure_time_AT_S01E01 clips:", len(nums), "start range:", min(n[0] for n in nums), "-", max(n[1] for n in nums))

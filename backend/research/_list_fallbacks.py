# -*- coding: utf-8 -*-
import json, io, sys
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"app")
from core.tutorial import _follow_options
# 简化：直接复用原型里的函数（从 _proto_tags 里 import 会执行主逻辑，改为手写收集）
import importlib.util
spec = importlib.util.spec_from_file_location("pt", r"research\_proto_tags.py")
# 不执行主逻辑，只拿 brief/tag_for/why_wrong 定义——直接读源再 exec 前半部分太麻烦，
# 这里重新收集 fallback 的真实词
d = json.load(io.open(r"app\data\grammar_tutorials.json", encoding="utf-8"))
seen = {}
for t in d["tutorials"]:
    teach = t.get("teach") or {}
    for m in teach.get("micro", []):
        fl = m.get("follow")
        if not fl or not fl.get("q"): continue
        ans = fl.get("answer","")
        opts = list((_follow_options(ans, fl.get("hint","")) or {}).values())
        for opt in opts:
            if opt == ans: continue
            key = (ans, opt)
            seen[key] = seen.get(key, 0) + 1
# 打印出现>=1 次且含常见真实词的 (ans, opt)
import re
real = []
for (a, o), c in seen.items():
    # 粗略判断 o 是否像真实词：不含重复后缀叠加
    if o.lower() in ("well","luck","lucky","care","shoe","shoes","passer-by","passers-bys","mouse","reads","to read","bus","buses","walk","wait","wait for","speak","speaks","work","works","knock","go","went","finish","live","lives","visit","visit","clean","help","have","has","had","borrow","cry","cries","fast","old","hard","heavy","much","many","more","most","minutes","minute","minute's","something","important something","anything important","an","a","the","a bus","a number of","number of","the numbers of","three thousands","thousand of","wait for","shall we","will we","do we","are we","when","before","while","since","as","for","though","even though","but","if","whether","unless","who","whom","which","where","why","how","no","none","both","either","neither","no one","anyone","everyone","nobody","everybody","other","others","the other","the others","another","mine","my","ours","your","yours","theirs","its","him","his","them","their","her","hers","us","our","i","you","he","she","we","they","it"):
        real.append((a, o))
print("真实词对数量:", len(real))
for a, o in sorted(set(real))[:60]:
    print(f"{a!r} <- {o!r}")

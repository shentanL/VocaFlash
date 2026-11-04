# -*- coding: utf-8 -*-
import urllib.request, json, sys
sys.stdout.reconfigure(encoding="utf-8")
g = json.load(urllib.request.urlopen("http://127.0.0.1:8300/api/words/collected?limit=300"))
names = [x["word"].lower() for x in g["words"]]
print("overcome 已在生词本:", "overcome" in names)
# 用一个不在生词本的词答模糊验证
# 先查一个肯定不在的词——用拼写错的 pole 确认在
print("pole 已在生词本:", "pole" in names)

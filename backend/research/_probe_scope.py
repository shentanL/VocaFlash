# -*- coding: utf-8 -*-
import urllib.request, sys
sys.stdout.reconfigure(encoding="utf-8")
raw = urllib.request.urlopen("http://127.0.0.1:8300/static/assets/tutorials.js?v=20260818g").read()
print("first 12 bytes:", raw[:12])
print("has BOM:", raw.startswith(b"\xef\xbb\xbf"))
print("IIFE open count:", raw.decode("utf-8").count("(function () {"))
print("IIFE close count:", raw.decode("utf-8").count("})();"))
# 定位 hlEn 定义所在的作用域层级：检查从文件头到 hlEn 之间有没有提前关闭 IIFE
txt = raw.decode("utf-8")
open_i = txt.find("(function () {")
close_i = txt.find("})();")
hl_i = txt.find("function hlEn")
coach_i = txt.find("function coachExample")
print("IIFE open at:", open_i, "close at:", close_i, "hlEn at:", hl_i, "coachExample at:", coach_i)

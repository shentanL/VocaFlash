# -*- coding: utf-8 -*-
import urllib.request, sys
sys.stdout.reconfigure(encoding="utf-8")
d = urllib.request.urlopen("http://127.0.0.1:8300/tutorials").read().decode("utf-8")
print("html has v=j:", "20260818j" in d)
lesson = urllib.request.urlopen("http://127.0.0.1:8300/api/grammar/tutorials/1/lesson").read().decode("utf-8")
print("api has options:", '"options": {"A"' in lesson)

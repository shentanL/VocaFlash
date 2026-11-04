# -*- coding: utf-8 -*-
import urllib.request, sys
sys.stdout.reconfigure(encoding="utf-8")
lesson = urllib.request.urlopen("http://127.0.0.1:8300/api/grammar/tutorials/1/lesson").read().decode("utf-8")
print("options in response:", "options" in lesson)
i = lesson.find("options")
print(lesson[i:i+70] if i >= 0 else "no options")

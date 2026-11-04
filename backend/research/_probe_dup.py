# -*- coding: utf-8 -*-
import io
raw = io.open(r"frontend\assets\tutorials.js", "rb").read()
txt = raw.decode("utf-8")
print("size:", len(txt))
print("launchCoach count:", txt.count("function launchCoach"))
print("coachExample count:", txt.count("function coachExample"))
print("renderList(); count:", txt.count("renderList();"))
print("})(); count:", txt.count("})();"))

# -*- coding: utf-8 -*-
import urllib.request, sys, re
sys.stdout.reconfigure(encoding="utf-8")
d = urllib.request.urlopen("http://127.0.0.1:8300/tutorials").read().decode("utf-8")
print("len", len(d))
print([m.group(0) for m in re.finditer(r'src="[^"]*?"', d)])
print([m.group(0) for m in re.finditer(r'href="[^"]*?"', d)])

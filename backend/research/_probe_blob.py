# -*- coding: utf-8 -*-
import io
blob = io.open(r"scripts\_tut_restore.js", encoding="utf-8").read()
i = blob.find("t.est_minutes")
print(repr(blob[i-30:i+90]))
print("contains:", "约 " in blob)

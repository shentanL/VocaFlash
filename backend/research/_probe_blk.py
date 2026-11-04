# -*- coding: utf-8 -*-
import io
d = io.open(r"scripts\_coach_block.js", encoding="utf-8").read()
print("block uses CRLF:", "\r\n" in d, "| LF-only lines:", d.count("\n"), "CRLF:", d.count("\r\n"))

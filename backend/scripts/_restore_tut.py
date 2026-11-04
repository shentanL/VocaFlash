# -*- coding: utf-8 -*-
import subprocess, io
out = subprocess.run(["git", "show", "HEAD:backend/frontend/assets/tutorials.js"],
                     capture_output=True, cwd=r"D:\远程传输\VocaFlash")
print("git show rc:", out.returncode, "bytes:", len(out.stdout))
io.open(r"scripts\_tut_restore.js", "wb").write(out.stdout)
print("restored blob saved")

import io, glob
import subprocess
# 用 node 校验语法
import os
node = r"C:\Users\superhacker\.cache\codex-runtimes\codex-primary-runtime\dependencies\node\bin\node.exe"
for f in sorted(glob.glob("backend/frontend/assets/*.js")):
    r = subprocess.run([node, "--check", f], capture_output=True, text=True, encoding="utf-8")
    print(("OK " if r.returncode == 0 else "FAIL ") + f, (r.stderr.strip()[:120] if r.returncode else ""))

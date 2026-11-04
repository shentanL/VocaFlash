import subprocess, glob
node = r"C:\Users\superhacker\.cache\codex-runtimes\codex-primary-runtime\dependencies\node\bin\node.exe"
for f in ["backend/frontend/assets/index.js", "backend/frontend/assets/study.js"]:
    r = subprocess.run([node, "--check", f], capture_output=True, text=True, encoding="utf-8")
    print(("OK " if r.returncode == 0 else "FAIL ") + f, r.stderr.strip()[:100] if r.returncode else "")

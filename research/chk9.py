import subprocess
node = r"C:\Users\superhacker\.cache\codex-runtimes\codex-primary-runtime\dependencies\node\bin\node.exe"
for f in ["study", "practice", "pronounce"]:
    r = subprocess.run([node, "--check", "backend/frontend/assets/%s.js" % f], capture_output=True, text=True, encoding="utf-8")
    print(f + ".js:", "OK" if r.returncode == 0 else r.stderr.strip()[:200])

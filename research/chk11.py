import subprocess
node = r"C:\Users\superhacker\.cache\codex-runtimes\codex-primary-runtime\dependencies\node\bin\node.exe"
r = subprocess.run([node, "--check", "backend/frontend/assets/study.js"], capture_output=True, text=True, encoding="utf-8")
print("study.js:", "OK" if r.returncode == 0 else r.stderr.strip()[:250])

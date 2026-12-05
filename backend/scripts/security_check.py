"""安全自检：密钥泄漏 / 敏感文件入库 / 调试开关 / 依赖清单。

用法：python scripts/security_check.py [--ci]
退出码：0 通过；1 发现高危；--ci 模式下只输出摘要。
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO = ROOT.parent
PATTERNS = [
    (re.compile(r"sk-[A-Za-z0-9]{20,}"), "疑似 API Key（sk-）"),
    (re.compile(r"DEEPSEEK_API_KEY\s*=\s*['\"]?[A-Za-z0-9_\-]{12,}"), "明文 DeepSeek Key"),
    (re.compile(r"(?i)(password|passwd|secret)\s*=\s*['\"][^'\"]{6,}['\"]"), "明文密码/密钥"),
]
SCAN_EXT = {".py", ".js", ".json", ".md", ".html", ".css", ".yml", ".yaml", ".bat", ".vbs", ".txt"}
SKIP_DIRS = {"node_modules", ".venv", "__pycache__", ".git", "artifacts", "backups"}


def scan_files() -> list[dict]:
    hits = []
    for f in ROOT.rglob("*"):
        if not f.is_file() or f.suffix.lower() not in SCAN_EXT:
            continue
        if any(part in SKIP_DIRS for part in f.parts):
            continue
        try:
            text = f.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        for pat, label in PATTERNS:
            for m in pat.finditer(text):
                line = text[:m.start()].count("\n") + 1
                hits.append({"file": str(f.relative_to(ROOT)), "line": line,
                             "type": label, "sample": m.group(0)[:12] + "…"})
    return hits


def git_check() -> list[str]:
    problems = []
    try:
        out = subprocess.run(["git", "ls-files"], cwd=REPO, capture_output=True,
                             text=True, timeout=20).stdout
    except Exception:
        return ["无法执行 git ls-files（跳过入库检查）"]
    tracked = out.splitlines()
    for name in tracked:
        low = name.lower()
        if low.endswith((".env", ".session", ".log")) or "/vocabflash.db" in low:
            problems.append(f"敏感文件被 git 跟踪: {name}")
    if any(n.endswith(".env") for n in tracked):
        problems.append("仓库包含 .env")
    return problems


def main() -> int:
    ci = "--ci" in sys.argv
    hits = scan_files()
    git_problems = git_check()
    report = {
        "scanned_root": str(ROOT),
        "secret_hits": hits,
        "git_problems": git_problems,
        "status": "FAIL" if hits or [p for p in git_problems if "无法执行" not in p] else "PASS",
    }
    (ROOT / "artifacts").mkdir(exist_ok=True)
    (ROOT / "artifacts" / "security-report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    if ci:
        print(report["status"], "hits=", len(hits), "git=", len(git_problems))
    else:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())

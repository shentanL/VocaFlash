"""E2E 冒烟（HTTP 层，只读）：页面 / 关键 API / 训练模式 / 阅读清单 / 今日任务。

用法：python scripts/e2e_smoke.py [--base http://127.0.0.1:8301]
写 artifacts/e2e-report.json；任何失败退出码 1。
浏览器级验证（四主题/多宽度）见 FINAL_TEST_REPORT.md 的真实记录。
"""
from __future__ import annotations

import argparse
import json
import time
import urllib.request
from pathlib import Path

PAGES = ["/", "/study", "/practice", "/ability", "/tutorials", "/essay", "/wrongs", "/history"]
APIS = ["/api/health", "/api/today/plan", "/api/ability/summary", "/api/ability/delayed?limit=5",
        "/api/reading/passages?limit=5", "/api/practice/grammar/status", "/api/practice/exams",
        "/api/stats/history", "/api/stats/selection_quality?days=30"]


def get(base, path, timeout=30):
    t = time.perf_counter()
    try:
        with urllib.request.urlopen(base + path, timeout=timeout) as r:
            body = r.read()
            return {"path": path, "status": r.status, "ms": round((time.perf_counter() - t) * 1000),
                    "bytes": len(body)}
    except Exception as e:  # noqa: BLE001
        return {"path": path, "status": getattr(e, "code", 0),
                "ms": round((time.perf_counter() - t) * 1000), "error": str(e)[:150]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:8301")
    args = ap.parse_args()
    rows = [get(args.base, p) for p in PAGES + APIS]
    failed = [r for r in rows if r["status"] != 200]
    report = {"base": args.base, "checked_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
              "checks": rows, "failed": failed, "passed": len(rows) - len(failed),
              "total": len(rows)}
    Path("artifacts").mkdir(exist_ok=True)
    Path("artifacts/e2e-report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())

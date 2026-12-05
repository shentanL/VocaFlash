"""关键接口性能与并发冒烟：真实请求本机服务，输出 P50/P95/P99 与错误率。

用法：python scripts/perf_check.py [--base http://127.0.0.1:8301] [--n 20]
结果写入 artifacts/perf-report.json（真实测量，不伪造）。
"""
from __future__ import annotations

import argparse
import json
import statistics
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ENDPOINTS = [
    ("GET", "/api/health", None),
    ("GET", "/api/today/plan", None),
    ("GET", "/api/ability/summary", None),
    ("GET", "/api/stats/selection_quality?days=365", None),
    ("GET", "/api/reading/passages?limit=10", None),
    ("GET", "/api/practice/grammar/status", None),
]


def one(base: str, method: str, path: str, body):
    url = base + path
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"Content-Type": "application/json"})
    t = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            r.read()
            return time.perf_counter() - t, r.status, None
    except Exception as e:  # noqa: BLE001
        return time.perf_counter() - t, getattr(e, "code", 0), str(e)[:120]


def pct(values, p):
    if not values:
        return None
    values = sorted(values)
    k = max(0, min(len(values) - 1, int(round((p / 100) * (len(values) - 1)))))
    return round(values[k] * 1000, 1)  # ms


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:8301")
    ap.add_argument("--n", type=int, default=20)
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()

    report = {"base": args.base, "n": args.n, "workers": args.workers,
              "measured_at": time.strftime("%Y-%m-%dT%H:%M:%S"), "endpoints": {}}
    for _, path, _ in ENDPOINTS:
        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            rows = list(ex.map(lambda _: one(args.base, "GET", path, None), range(args.n)))
        lat = [r[0] for r in rows]
        errors = [r[2] for r in rows if r[1] != 200]
        report["endpoints"][path] = {
            "count": len(rows), "errors": len(errors),
            "error_rate": round(len(errors) / len(rows), 4),
            "p50_ms": pct(lat, 50), "p95_ms": pct(lat, 95), "p99_ms": pct(lat, 99),
            "max_ms": round(max(lat) * 1000, 1),
        }
    Path("artifacts").mkdir(exist_ok=True)
    out = Path("artifacts/perf-report.json")
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    print("saved:", out)


if __name__ == "__main__":
    main()

# -*- coding: utf-8 -*-
"""数据完整性审计 CLI（只读）。

用法（在 backend/ 下）：
    ./.venv/Scripts/python.exe scripts/audit_data.py
    ./.venv/Scripts/python.exe scripts/audit_data.py --db path/to/vocabflash.db

退出码：0=无违规；1=有 error 级违规；2=数据库不存在/打不开。
"""
import argparse
import json
import os
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.audit import audit, summary  # noqa: E402

DEFAULT_DB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                          "vocabflash.db")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=DEFAULT_DB)
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    args = ap.parse_args()
    if not os.path.exists(args.db):
        print(f"数据库不存在: {args.db}")
        return 2
    conn = sqlite3.connect(args.db)
    try:
        violations = audit(conn)
    finally:
        conn.close()
    s = summary(violations)
    if args.json:
        print(json.dumps({"summary": s, "violations": violations}, ensure_ascii=False, indent=2))
    else:
        print(f"审计: {os.path.basename(args.db)}  error={s['errors']} warn={s['warnings']}")
        for x in violations[:50]:
            print(f"  [{x['severity']}] {x['code']}: {x['detail']}")
        if not violations:
            print("  ✅ 无违规")
    return 0 if s["errors"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())

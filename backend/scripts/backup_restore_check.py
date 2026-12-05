"""备份 → 恢复 → 校验（真实执行，不是只生成备份文件）。

用法：python scripts/backup_restore_check.py
流程：
1. sqlite3 backup API 复制生产库到 artifacts/backups/
2. 对副本做 PRAGMA integrity_check
3. 统计关键表行数
4. 把副本「恢复」到临时路径并重新统计，逐表比对
5. 输出 artifacts/backup-restore-report.json；任何不一致退出码 1
"""
from __future__ import annotations

import json
import sqlite3
import tempfile
import time
from pathlib import Path

DB = Path("vocabflash.db")
OUT = Path("artifacts/backups")
TABLES = ["words", "review_state", "session_answers", "study_sessions",
          "ability_events", "delayed_tests", "daily_stats", "wrong_questions"]


def counts(path: Path) -> dict:
    con = sqlite3.connect(path)
    try:
        out = {}
        for t in TABLES:
            try:
                out[t] = con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
            except sqlite3.OperationalError:
                out[t] = None
        return out
    finally:
        con.close()


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup = OUT / f"vocabflash-{stamp}.db"

    src = sqlite3.connect(DB)
    dst = sqlite3.connect(backup)
    with dst:
        src.backup(dst)
    src.close()
    dst.close()

    con = sqlite3.connect(backup)
    integrity = con.execute("PRAGMA integrity_check").fetchone()[0]
    con.close()
    before = counts(DB)
    backup_counts = counts(backup)

    with tempfile.TemporaryDirectory() as td:
        restored = Path(td) / "restored.db"
        b = sqlite3.connect(backup)
        r = sqlite3.connect(restored)
        with r:
            b.backup(r)
        b.close()
        r.close()
        after = counts(restored)

    ok = integrity == "ok" and backup_counts == after == before
    report = {
        "checked_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "source": str(DB), "backup": str(backup),
        "backup_bytes": backup.stat().st_size,
        "integrity_check": integrity,
        "counts_source": before, "counts_backup": backup_counts,
        "counts_restored": after, "identical": ok,
    }
    Path("artifacts").mkdir(exist_ok=True)
    Path("artifacts/backup-restore-report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

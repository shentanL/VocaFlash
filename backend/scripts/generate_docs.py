"""从真实代码/数据库生成 API 与数据字典文档（不做手写猜测）。"""
from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
OUT = ROOT.parent


def api_spec() -> None:
    from app.main import app
    spec = app.openapi()
    lines = ["# FINAL_API_SPEC", "",
             "> 由 `backend/scripts/generate_docs.py` 从 FastAPI OpenAPI 生成；"
             "与运行代码一致，勿手工改。", "",
             f"共 {len(spec.get('paths', {}))} 个路径。", ""]
    for path, methods in sorted(spec.get("paths", {}).items()):
        for method, info in methods.items():
            if method.lower() not in {"get", "post", "put", "delete", "patch"}:
                continue
            summary = info.get("summary") or ""
            params = [p.get("name") for p in info.get("parameters", [])]
            body = ""
            rb = info.get("requestBody") or {}
            if rb:
                body = " body"
            lines.append(f"- `{method.upper()} {path}` — {summary}"
                         + (f"；参数: {', '.join(params)}" if params else "") + body)
    (OUT / "FINAL_API_SPEC.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def data_dict() -> None:
    con = sqlite3.connect(ROOT / "vocabflash.db")
    tables = [r[0] for r in con.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
    lines = ["# FINAL_DATA_DICTIONARY", "",
             "> 由 `backend/scripts/generate_docs.py` 从生产库 schema 生成。", "",
             f"共 {len(tables)} 张表。", ""]
    for t in tables:
        try:
            n = con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
        except Exception:
            n = "?"
        lines.append(f"## {t}（{n} 行）")
        lines.append("")
        lines.append("| 列 | 类型 | 默认 | 非空 |")
        lines.append("|---|---|---|---|")
        for cid, name, typ, notnull, dflt, pk in con.execute(f"PRAGMA table_info({t})"):
            lines.append(f"| {name} | {typ} | {dflt} | {'是' if notnull else ''} |")
        lines.append("")
    con.close()
    (OUT / "FINAL_DATA_DICTIONARY.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    api_spec()
    data_dict()
    print("generated FINAL_API_SPEC.md / FINAL_DATA_DICTIONARY.md")

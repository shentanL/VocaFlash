"""UI-overhaul harness launcher — runs the real backend against a TEST COPY of the DB.

Never point this at the real vocabflash.db. Usage:
  python -m uvicorn launch_app:app --app-dir backend/research/ui-harness --port 8301

DB path comes from VF_TEST_DB env var or argv[1].
"""
import os
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]  # .../backend
sys.path.insert(0, str(BACKEND_DIR))

DB_PATH = os.environ.get("VF_TEST_DB") or (sys.argv[1] if len(sys.argv) > 1 else None)
if DB_PATH is None:
    raise SystemExit("VF_TEST_DB 未设置：请给一个测试库副本路径（禁止指向真实库）")

from app.main import create_app  # noqa: E402

app = create_app(db_path=str(Path(DB_PATH).resolve()))

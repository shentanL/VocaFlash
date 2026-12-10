# UI Harness — VocaFlash front-end overhaul verification (Phase 0 baseline)

Playwright-based verification harness for the UI redesign (see
`IMPLEMENTATION-MASTER-PROMPT.md` §13 / `UI-REDESIGN-SPECIFICATION.md` §7).

## Requirements
- Node ≥ 18 + `npm install playwright@1.62.0` (chromium-1234 cached on this machine)
- Python backend venv (`.venv` in `backend/`, see `backend/requirements.txt`)
- A **copy** of the database (never the real `vocabflash.db`):
  `python -c "import sqlite3; s=sqlite3.connect('backend/vocabflash.db'); d=sqlite3.connect('vf-test.db'); s.backup(d)"`

## Run (real backend, DB copy)
```bash
# 1. start backend on port 8301
VF_TEST_DB=/path/to/vf-test.db \
  backend/.venv/Scripts/python -m uvicorn launch_app:app \
  --app-dir backend/research/ui-harness --port 8301

# 2. capture baseline
cd backend/research/ui-harness
BASE_URL=http://127.0.0.1:8301 OUT=../../ui-baseline node capture_baseline.mjs
```

Baseline output (git-ignored): `ui-baseline/screenshots|network|console/`
naming: `<page>__<theme>__<width>.png|.jsonl|.log`

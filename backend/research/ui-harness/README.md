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

## ⚠️ Determinism rule: reducedMotion is mandatory
The pages ship `cardIn` entrance animations (450 ms). Screenshots taken at
+400 ms catch them at different phases **across browser sessions**, producing
phantom pixel diffs (~7 000 px/card) that masquerade as regressions.
All contexts must use `reducedMotion: 'reduce'` (the app honours
`prefers-reduced-motion`). With it, two independent sessions render
**pixel-identical** (verified 0 px diff). `capture_baseline.mjs` and
`pixel_gate.mjs` already set it.

## Scripts
| file | purpose |
|---|---|
| `capture_baseline.mjs` | 10 pages × 4 themes × 3 widths: screenshots + console + ordered `/api/` calls |
| `pixel_gate.mjs` | capture now and pixel-diff against a baseline dir (exit 1 on any diff) |
| `compare_dirs.mjs` | offline pixel-diff of two existing screenshot dirs |
| `rawdiff.mjs` | direct RGBA compare → diff count + bbox + hot rows (localise regressions) |
| `launch_app.py` | uvicorn launcher bound to a test DB copy (`VF_TEST_DB`) |

# VocaFlash Mechanical Cartoon Full Rebuild — Change Report

Date: 2027-01-01 · Baseline: `1cac562` (20261231 source package) · Working tree repo: `D:\VocaFlash-完整可运行版-20260906\VocaFlash`

## Summary

Upgraded the Blueprint v1.0 mechanical-workshop UI from hand-drawn-only SVGs to a generated-art-backed implementation, aligned the homepage with the supplied master reference layout (176px sidebar, greeting plaque, circular progress ring, generated mascot + CTA, tasks, abilities, achievements, todo, arena banner), applied route-specific generated backdrops across every page, added the four-button active-study layout + right queue panel, and added illustrated vocabulary thumbnails with graceful fallback.

## Files changed

### New
- `backend/frontend/assets/art/mascot/{mascot-driver,mascot-avatar,mascot-study,mascot-encouragement}.png`
- `backend/frontend/assets/art/backgrounds/{bg-home-workshop,bg-vocab-library,bg-study-room,bg-weekly-arena,bg-weekly-result}.webp`
- `backend/frontend/assets/art/illustrations/{ability-workshop,practice-workshop,achievement-hall,wrongs-archive}.png`
- `backend/frontend/assets/art/empty-states/{empty-words,empty-history}.png`
- `backend/frontend/assets/art/branding/vocaflash-logo.svg`
- `backend/frontend/assets/art/decorations/{workshop-decoration-sheet,achievement-badge-sheet}.png`
- `backend/frontend/assets/art/ASSET_MANIFEST.md`, `docs/ASSET_MANIFEST.md`
- `design/reference/home-dashboard-reference.webp`, `design/reference/full-site-layout-reference.webp`
- `docs/visual/reconstruction/*` (home 1456/1672/390, study entry+active, vocab, practice, weekly, wrongs, history, tutorials, essay, pronounce, contact sheet, side-by-side, overlay, diff)
- `FINAL_VISUAL_QA_REPORT.md`, `CHANGE_REPORT.md`

### Modified
- `backend/frontend/assets/index.js` — exact greeting text (`Good morning!` / `今天也要成为更强的自己！`); circular progress ring + today target/completed stats; generated mascot PNG; double chevron CTA.
- `backend/frontend/assets/app.js` — nav label `首页`; generated avatar logo path.
- `backend/frontend/assets/workshop/workshop.js` — generated home background; `body[data-ws-page]` route tagging.
- `backend/frontend/assets/workshop/workshop.css` — sidebar 176px; generated backgrounds per route; refined cards/plaque/ring/CTA/abilities/arena; 4-column rate buttons with colour semantic fills; study queue panel; vocab thumbnail styles; compact-height dashboard rules (fits 1456×819 / 1672×941); weekly report background; page-head illustrations.
- `backend/frontend/assets/study.js` — queue aside (real new/review counts); empty-image slot now workshop art strip (no "暂无配图" placeholder).
- `backend/frontend/assets/vocab.js` — illustrated thumbnail per word card using real `wordimg` when available + deterministic generated illustration fallback + letter chip; no data/queue logic changed.
- `backend/frontend/assets/weekly.js` — report wrapped in `.weekly-report` so result celebration background can frame real report cards.
- All 12 `backend/frontend/*.html` — asset versions bumped to `?v=20270101a6`.
- `backend/tests/test_workshop_ui.py` — nav label updated to `首页`; new generated-art existence/usage assertions (`test_generated_art_assets_exist_and_are_used`).
- `docs/asset-bible.md`, `docs/visual-regression.md`, `docs/qa-report.md` — reconstruction notes appended.
- `README.md` — reconstruction section added.

### Removed
- None (no file deletion; old workshop SVGs retained as fallback/original assets).

## Art generation record

- Service: Zhipu BigModel `https://open.bigmodel.cn/api/paas/v4/images/generations`, model `cogview-3-flash`, using existing `ZHIPU_API_KEY` from local `backend/.env` (never printed or committed). No paid plan or new external subscription was purchased.
- Post-processing: watermark strip cropped from 1344×768 backgrounds (→1344×724 WebP); `rembg` (u2net session, downloaded locally to `C:\Users\14845\.rembg`) for alpha; trim/pad; removed isolated magenta residue on `empty-words.png`.
- Raw generations retained outside repo: `D:\Hermes\cache\scratch\zhipu_raw\`.
- `rembg`/`onnxruntime` installed locally for processing only; not added to runtime requirements.

## Verification record

- JS syntax: `node --check` on `index.js`, `app.js`, `vocab.js`, `study.js`, `weekly.js`, `workshop/workshop.js` → OK.
- `pytest tests/test_workshop_ui.py tests/test_frontend_security.py -q` → 10 passed.
- Art path check: 12 distinct `/static/assets/art/*` references, 0 missing; all 18 required files present.
- Browser (Chromium via Hermes browser harness, real server 8301; active session on DB copy):
  - home 1456×819 `docH=819`, 1672×941 `docH=941`, 390/320 no overflow, 0 small targets;
  - inner pages 1456×819 all 200 / h1=1 / no JS errors / no horizontal overflow;
  - active study: 4 buttons in one row 93×67, bottom 790/819, queue real counts, no overflow.
- Visual diff vs 1672×941 master reference: MAE 58.22, 63.9% pixels >40 difference — layout aligned, art/pixel match not identical.

## Post-delivery fix: vocabulary library original images (2027-01-01)

- Root cause: the new thumbnail markup requested `/static/wordimg/{id}.jpg`, but the backend mounts the approved picture bank at `/wordimg/...` (DB `image_url`, e.g. `/wordimg/35320.jpg`), so every request 404ed and the generated fallback art was displayed.
- Fix:
  - `backend/frontend/assets/vocab.js`: removed generated `THUMB_FALLBACKS`; cards render `w.image_url` (original approved Pixabay/word image) when present; otherwise a plain paper letter tile.
  - `backend/app/routers/decks.py` `_deck_words_cached`: exposes `image_url` from the `words` table; when the current deck row has no image, reuses the same word's approved image from another deck (616 words benefit, e.g. `abnormal` → `/wordimg/40622.jpg`).
  - `vocab.js?v=20270101a8` in all HTML pages; `test_workshop_ui.py` guards against `/static/wordimg/` and `THUMB_FALLBACKS` returning.
- Verification: `pytest tests/test_workshop_ui.py -q` → 6 passed; `node --check vocab.js` OK; browser at 1456×819: 24 cards, 20 original images shown, 18 loaded immediately within viewport (rest lazy), 0 broken, 4 words without any approved image show letter tile; no horizontal overflow. Updated screenshot: `docs/visual/reconstruction/vocab-1456x819.png`.

## Commit

- Local commit on `main` (not pushed; push still requires explicit user instruction per project skill rule): message `feat: mechanical cartoon full rebuild with generated art and reference-aligned layout` — see `git log -1` for hash. Prior local commit `1cac562` remains below it.

## V2.0 ultimate reconstruction (2027-01-01, after audit report)

Input: `VocaFlash_最新源码逐页视觉审查_20270101.md` + evidence ZIP + `VocaFlash-main` tree at `da27994`.

### Added
- `backend/frontend/ability.html` + `assets/ability.js` — independent `/ability` page: 4-dimension cards, real sample/accuracy, delayed retention 24h/7d/30d, mastery tiers, weak-word tabs, training links; `/ability` registered in `app/main.py`; nav href `/ability`.
- New distinct mascot poses: `art/mascot/mascot-study.png` (studying at desk) and `art/mascot/mascot-encouragement.png` (thumbs-up), both separately generated and alpha-keyed; SHA-256 differs from driver/avatar.
- New screenshots: `ability-1456x819.png`, `practice-hall-1456x819.png`, `m-{ability,practice,history,weekly,wrongs}-390.png`; refreshed home/history/weekly/wrongs/vocab/study-active/contact-sheet/comparison images.

### Modified
- `backend/app/routers/decks.py` — deck word list now carries `image_url` (same word other-deck fallback when missing) — enables original vocab images.
- `backend/app/main.py` — `/ability` route.
- `backend/frontend/assets/app.js` — nav `/ability`.
- `assets/practice.js` — training hall landing (`renderHall`, 7 modules, real counts); module click enters preserved grammar/exam/custom flows; `examFocus` cloze/reading.
- `assets/history.js` — rebuilt dashboard: 4 stat cards, 30-week heatmap (real daily API), 14-day bars, ability overview, weekly history, collapsible original timeline.
- `assets/weekly.js` — weekly arena hero with status/CTA and mascot; existing rules/assessment history preserved.
- `assets/wrongs.js` — list-first cards with collapsed `.wc-detail`, summary button toggle; all original actions preserved.
- `assets/study.js` — advanced knowledge folded into `<details class="fc-more">` (stopPropagation), queue mascot; active card compact.
- `assets/index.js` — ability cards/CTA link to `/ability`.
- `assets/workshop/workshop.css` — V2 P1 page styles (ability, history, practice hall, weekly hero, wrongs collapse, fc-more), warm heatmap overrides, background/page-heads.
- Backgrounds `art/backgrounds/*.webp` — bottom watermark strip cropped, Lanczos exported to 2560×1440.
- All HTML asset versions bumped to `20270101a10`; `ability.html` added.
- `tests/test_workshop_ui.py` — V2 static assertions (ability route/page, practice hall, history heatmap, weekly hero, wrongs collapse, vocab image_url, distinct mascot hashes).
- `FINAL_VISUAL_QA_REPORT.md` rewritten for V2; `docs/ASSET_MANIFEST.md` updated; `docs/qa-report.md` appended.

### Verification
- Targeted pytest: 176 passed, 2 skipped (68.15s) across workshop UI, frontend security, practice, study, weekly, ability modes, v3 ability.
- JS `node --check` all edited files OK.
- Browser: all new routes h1=1, 0 JS errors, no overflow; mobile 390 no overflow/0 small targets; interactions verified (practice cloze 24 sections, wrongs expand one, ability weak tab, study details closed & 4 buttons bottom 715/819).
- Homepage comparison: MAE 58.45 / 63.9%→64.3% pixels >40; not pixel-identical.
- Full 7-min suite not re-run after V2; targeted suites passed.

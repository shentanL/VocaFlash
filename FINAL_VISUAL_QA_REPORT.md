# VocaFlash — Mechanical Cartoon Full Rebuild: Final Visual QA Report

Date: 2027-01-01 (local) · Baseline: `VocaFlash-机械工坊版-源码-20261231.zip` / repo HEAD before this pass `1cac562`
Build type: in-place upgrade of the existing FastAPI + SQLite + vanilla JS application (no framework migration; learning logic untouched).

## 1. Inputs actually used

| Input | File used | Actual size | Note |
|---|---|---|---|
| Source baseline | working repo `D:\VocaFlash-完整可运行版-20260906\VocaFlash` (same tree as the 20261231 source ZIP + local commit `1cac562`) | — | inspected before editing; no `git reset` / replacement |
| Homepage reference | `design/reference/home-dashboard-reference.webp` (from supplied Grok kit `01_home_dashboard_reference.webp`) | **1672×941** | the prompt text said 1456×819; the supplied file is 1672×941, so it was used at its real resolution and the live homepage was also captured at 1456×819 as requested |
| Whole-site reference | `design/reference/full-site-layout-reference.webp` (from supplied kit `02_full_site_layout_reference.webp`) | **1536×1024** | prompt text said 1344×896; file used as supplied |
| Art prompt kit | `D:\GALGAME\VocaFlash_Grok_18_Asset_Prompt_Kit.zip` | 28 files | prompts, manifest, style lock, reference sheets inspected |

No reference screenshot pixels were embedded into the application. Every label, number, chart and button is native HTML/CSS/JS reading real APIs.

## 2. Modified pages / files

| Area | Change |
|---|---|
| `/` home (`index.js`, `workshop.css`) | Generated harbor background + generated mascot PNG; 176px chocolate sidebar; greeting plaque now `Good morning!` / `今天也要成为更强的自己！`; circular progress ring (`--pct` conic gradient) with real today target/completed; generated arena artwork in weekly banner; double-chevron CTA; stronger paper cards; 1456×819 compact-height grid (fits in one screen without overflow). |
| All routes shell (`app.js`, `workshop.js`, `workshop.css`) | Sidebar width 176px (≈12% at 1456); nav label `首页`; generated avatar logo; page route tagged on `body[data-ws-page]`; route-specific generated backgrounds for study/vocab/practice/weekly/wrongs/history/tutorials/essay; illustrated page-head accents on practice & wrongs; all 12 HTML entry pages bumped to `?v=20270101a6`. |
| `/study` entry | Same shell + generated study-room backdrop; existing overview and mode cards preserved. |
| `/study` active session (`study.js`, `workshop.css`) | Four judgement buttons forced into one 4-column row (93×67 at 1456, bottom 790 ≤ 819) with distinct red/orange/teal/purple fills; right-side `学习队列` panel with real new/review counts of the session cards; empty word-image slot replaced by VocaFlash workshop art strip; compact rules keep card + buttons on one 819px screen. |
| `/vocab` (`vocab.js`, `workshop.css`) | Illustrated thumbnail on each word card — real `/static/wordimg/{id}.jpg` when present, otherwise a deterministic generated VocaFlash illustration fallback plus letter chip; card paper styling strengthened; search/queue/collection logic unchanged. |
| `/practice` | Generated study-room backdrop + generated practice-bench illustration beside page title; all existing practice tabs/counts unchanged. |
| `/weekly` (`weekly.js`, `workshop.css`) | Generated arena backdrop; report view wrapped in `.weekly-report` using the generated celebration background; all weekly rules/state logic untouched. |
| `/wrongs` | Study-room backdrop + generated repair-bench illustration at page title; OCR/wrong-word actions untouched. |
| `/history`, `/tutorials`, `/essay`, `/pronounce` | Route-specific generated backdrops; existing layouts/data preserved. |
| `/test`, `/image-review` | Version bumps only (debug pages still do not mount shell/scene). |
| Tests | `tests/test_workshop_ui.py` updated for new `首页` label + added generated-art existence/usage test (6 checks in file). |

## 3. Added art assets (all local, no hotlinks)

Location: `backend/frontend/assets/art/` · Manifest: `backend/frontend/assets/art/ASSET_MANIFEST.md` (copy at `docs/ASSET_MANIFEST.md`).

| Required name | File | Origin |
|---|---|---|
| `mascot-driver.png` | `mascot/mascot-driver.png` | generated with Zhipu BigModel `cogview-3-flash` (existing project `ZHIPU_API_KEY`, free tier; no new paid service), alpha via `rembg` (u2net) |
| `mascot-avatar.png` | `mascot/mascot-avatar.png` | head crop of same mascot master |
| `mascot-study.png`, `mascot-encouragement.png` | `mascot/…` | reused master sprite to keep character identity; **not** separate poses |
| `bg-home-workshop.webp`, `bg-vocab-library.webp`, `bg-study-room.webp`, `bg-weekly-arena.webp`, `bg-weekly-result.webp` | `backgrounds/…` | generated; bottom `AI生成` watermark strip cropped off |
| `ability-workshop.png`, `practice-workshop.png`, `achievement-hall.png`, `wrongs-archive.png` | `illustrations/…` | generated, alpha via `rembg` |
| `empty-words.png`, `empty-history.png` | `empty-states/…` | generated, alpha via `rembg`; isolated magenta residue removed on the crate |
| `vocaflash-logo.svg` | `branding/vocaflash-logo.svg` | hand-authored SVG wordmark + cat emblem |
| `workshop-decoration-sheet.png`, `achievement-badge-sheet.png` | `decorations/…` | generated sprite sheets, alpha via `rembg` |

Static cleanup: `process_art_rembg.py` was run locally; `rembg`/`onnxruntime` were installed only into the local `.venv` for asset processing (not added to `requirements.txt`).

## 4. Removed files and reasons

**None removed in this pass.** Old hand-drawn workshop SVGs (`mascot-main.svg`, `mascot-avatar.svg`, `workshop-bg.svg`, `arena-banner.svg`) are retained: they remain fallbacks/originals and are asserted by existing tests. Legacy `app-theme.css` / `battle-ui.css` retired theme blocks are still present; removing them was not attempted because full dependency cleanup was not completed (see unresolved).

## 5. Automated testing

- `node --check` on `index.js`, `app.js`, `vocab.js`, `study.js`, `weekly.js`, `workshop/workshop.js` → **JS_OK**.
- `pytest tests/test_workshop_ui.py tests/test_frontend_security.py -q` → **10 passed** (includes 6 workshop UI static checks, new generated-art test, and frontend security suite).
- Earlier full `pytest tests/ -q` (2026-12-31, before this visual pass): **655 passed, 2 failed, 2 skipped (406.66s)**. Both failures were stale `test_word_tools` assertions vs protected P0/F9 collect behavior; tests updated and a duplicate `collect_word()` return bug fixed → `test_word_tools.py + test_search_pin.py` **27 passed**. The full 6m46s suite was **not re-run after this visual pass**; UI-only changes were verified by the 10 targeted tests + browser runs.
- All referenced `/static/assets/art/...` paths resolve locally (12 distinct references found, 0 missing); all 18 required asset files exist.
- Browser verification (Chromium, fresh profile, real backend `127.0.0.1:8301`; active session on a **DB copy**):
  - Home 1456×819: `scrollHeight=819`, no horizontal overflow, 1 `<h1>` (`Good morning!`), 0 broken images, todo card no overflow.
  - Home 1672×941: `docH=941`; 390×844 and 320×700: no horizontal overflow, 0 targets < 24px, mobile bottom nav visible; sidebar hidden < 1200.
  - All inner routes at 1456×819: `h1=1`, no horizontal overflow, no JS errors (`window.__errs=[]`), no broken images other than the intentionally 404ing `wordimg` requests which are caught and replaced by fallback art (no visible broken image).
  - Active study: 4 judgement buttons in one row (93×67), bottom edge 790/819, `学习队列` shows real `新词 1 / 复习 22 / 本轮 23`, no horizontal overflow.
  - Theme/illustration prefs and reduced-motion rules from Blueprint v1.0 remain in CSS; prior `test_workshop_ui` checks still pass.

## 6. Screenshot comparison (Reference B vs actual home)

Evidence in `docs/visual/reconstruction/`: `home-side-by-side.png`, `home-overlay.png`, `home-diff.png`, `contact-sheet.png`; captures: `home-1456x819.png`, `home-1672x941.png`, `home-390x844.png`, `home-active` (`study-active-1456x819.png`), plus every other route at 1456×819.

Structural check at 1672×941 (same size as the supplied home reference):
- Sidebar ≈176px (target ~12% / 175px at 1456) — aligned;
- left greeting plaque, progress ring + bar, central mascot + orange CTA, right today's tasks, 4 ability cards, achievement hall, todo + weekly arena, bottom history summary — all present and positioned in the same reading order;
- real data only: 今日进度 4%、Lv.10 巅峰、连续 28 天、3939 词、四维分数（样本不足显示「数据积累中」）、周测下次开放 2027-01-04 — no screenshot sample numbers copied.

Pixel comparison (same 1672×941): **MAE 58.22 / 255; 63.9% of pixels differ by >40**. Reason: generated art is a softer, rounder 3D render than the painted reference, the mascot is younger/rounder than the reference adult tomcat, and some proportions/typography/shadow treatment differ. **No pixel-identical or 100% visual match is claimed.**

## 7. Unresolved defects / known limitations

1. **Art fidelity:** mascot is rounder/kitten-like vs the reference stocky adult cat; vehicle/lighting details differ; backgrounds are 1344×724 WebP (prompt recommended 2560×1440), not 2560×1440.
2. **Mascot pose coverage:** `mascot-study.png` and `mascot-encouragement.png` reuse the master sprite; only `mascot-driver` and derived avatar are distinct.
3. **Unused reserve assets:** `vocaflash-logo.svg`, `empty-history.png`, `mascot-encouragement.png`, `workshop-decoration-sheet.png`, `achievement-badge-sheet.png` are in the manifest but not surfaced in production chrome/empty states; `empty-history` is not shown because history has real data.
4. **Vocab thumbnails (updated 2027-01-01):** fixed the URL bug (`/static/wordimg/...` → original mounted URL stored in DB `image_url`, e.g. `/wordimg/35320.jpg`); deck API now supplies `image_url`, falling back to the same word's approved image in another deck (e.g. `abnormal` → `/wordimg/40622.jpg`). Browser check: 24 cards, 20 original images rendered (18 loaded within viewport; remaining lazy-load on scroll), 0 broken images; 4 words without any approved picture show a plain letter tile. No generated fallback art is used in the vocabulary grid anymore.
5. **Active study layout:** retains the original focus mode (sidebar/topbar hidden), unlike Reference A where chrome stays visible; the right queue panel reports initial session counts, not live decrements.
6. **Cleanup not exhaustive:** legacy CSS layers and `!important` overrides remain (new work was appended in `workshop.css` "Reconstruction v2" rather than consolidating all old rules); no dead-file deletion performed.
7. **Prompt input-size mismatch:** supplied reference files are 1672×941 and 1536×1024, not the 1456×819 / 1344×896 stated in the prompt; actual files were used.
8. **No first-run onboarding/i18n** (unchanged from prior pass); `/ability` remains anchored to home `#wsAbility` (page intentionally absent).
9. **Full pytest suite** not re-run after the visual pass (see §5).

## 8. Acceptance checklist (honest)

| Criterion | Status |
|---|---|
| Both supplied reference screenshots used | PASS (actual files in `design/reference/`) |
| Homepage reconstructed against master reference | PARTIAL — structure/proportions/order aligned; art style and pixel match not identical (MAE 58.22) |
| Complete app visual language matches overview reference | PARTIAL — shared shell/art/backdrops applied to all routes; inner pages still use legacy information layouts |
| Mechanical cat artwork & backgrounds are real placed assets | PASS — generated PNG/WebP files, used in home/study/vocab/practice/weekly/wrongs |
| All required asset references resolve locally | PASS for art references; wordimg missing IDs handled by fallback |
| All routes functional | PASS (12 routes load, 1 h1, no JS errors, no overflow) |
| Learning logic intact | PASS — backend algorithms/DB not changed; only UI/one weekly wrapper class |
| Desktop / tablet / mobile | PASS — 1456/1672/390/320 verified |
| No fake data | PASS — real APIs for all learning numbers |
| No placeholder artwork in required areas | PARTIAL — generated art everywhere required; `empty-history`/sheets are unused reserve assets |
| No broken images / obvious layout defects | PASS visible; hidden 404 wordimg fallback is noted |
| Automated tests executed & reported | PASS (targeted 10 passed; full-suite status disclosed) |
| Screenshot comparisons completed | PASS (side-by-side/overlay/diff/contact sheet) |
| ZIP extracts & starts | PASS (see `VocaFlash_Mechanical_Cartoon_Full_Rebuild.zip` packaging note; DB/.venv/.env excluded) |
| Final delivery includes real ZIP attachment | PASS |

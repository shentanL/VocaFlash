# VocaFlash — FINAL Mechanical Workshop V2.0 Visual QA Report

Date: 2027-01-01 (local) · Task: ULTIMATE RECONSTRUCTION V2.0
Baseline: repo `da27994` (after image-path fix) · Final commit: see `git log -1` (local, not pushed).

## 1. Inputs inspected

- Working repo `D:\VocaFlash-完整可运行版-20260906\VocaFlash` (source + assets + tests + docs).
- Audit report `VocaFlash_最新源码逐页视觉审查_20270101.md` and evidence ZIP `VocaFlash_视觉审查证据包_20270101.zip` (screenshots + manifest read).
- Reference files: `design/reference/home-dashboard-reference.webp` (**1672×941**) and `design/reference/full-site-layout-reference.webp` (**1536×1024**) — actual supplied dimensions; prompt text cited 1456×819 / 1344×896, so real files were used and live home was additionally captured at 1456×819.
- Full route/CSS/JS/API/DB/asset audit performed before edits (see `CHANGE_REPORT.md`); existing FSRS/queue/API/data contracts were not modified.

## 2. Page-by-page changes

| Route | What changed in V2.0 |
|---|---|
| `/` | Generated home background recropped (bottom watermark strip removed) and exported at 2560×1440; 176px chocolate sidebar; `Good morning!` plaque; circular progress ring + today goal/completed; generated mascot PNG; double-chevron CTA; generated arena artwork; task/ability/achievement/todo panels; compact grid fits 1456×819 and 1672×941 (docH=819 / 941). Ability cards now link to `/ability`. |
| `/study` entry | Same workshop shell + generated study-room backdrop. |
| `/study` active | Four judgement buttons in one row (93×67, bottom ≤ 819 at 1456×819); right `学习队列` panel with real new/review counts and mascot-study art; word-image slot uses original word image when available, otherwise workshop art strip; **advanced knowledge (collocations / word forms / affix / related / confusables / phonemes) now folded into a `<details>` “展开更多” block** (closed by default, click does not flip card); compact rules keep scrollHeight=819. |
| `/vocab` | Fixed image pipeline: uses API `image_url` from DB `/wordimg/{id}.jpg` (the original approved word pictures), no `/static/wordimg` wrong path and no generated-art rotation fallback. Deck API supplies `image_url`, falling back to the same word's approved picture in another deck (e.g. `abnormal` → `/wordimg/40622.jpg`). Words with no approved image show a neutral letter tile. 24-card check: 20 original images rendered, 18 in-viewport loaded, 0 broken. |
| `/ability` | **New independent route/page** (`ability.html` + `ability.js`, route registered in `main.py`, nav link `/ability`). Real `/api/ability/summary` + `/api/ability/weak?dim=...`: 2×2 four-dimension cards (accuracy, attempts, correct, words, sample<20 → 数据积累中), delayed retention (24h/7d/30d real tested/pending), mastery distribution, weak-word list with dimension tabs, links to training. Illustration `ability-workshop.png`. |
| `/practice` | **New training hall landing** (`renderHall`): illustrated intro with real grammar-bank/exam counts (1171 / 1739), 7 module cards (语法专项, 词义辨析, 固定搭配, 历年真题, 完形填空, 阅读理解, 自建题库). Clicking a module enters the preserved original flow: grammar category filter, exam type focus (cloze/reading), custom bank. Direct `?tab=...` URLs keep old behavior. |
| `/weekly` | **New arena hero** with generated arena background, `每周竞技场` h1, rules line, real status/eligible/next-open text, real CTA that triggers start/resume/result or scrolls to the status card; generated encouragement mascot; action cards, history and remediation list preserved below. Report view framed by generated result background. Weekly rules/lock/timing logic untouched. |
| `/wrongs` | **List-first archive**: wrong-question cards render collapsed by default with summary row (stem preview, wrong count, last date, status); clicking “展开详情” reveals original exam paper/options/explanation/actions. Verified: 38 cards, 0 open initially; click opens 1 detail and changes arrow to 收起详情; OCR/manual/AI/reason/bulk actions preserved. |
| `/history` | **New dashboard**: 4 real stat cards (active days / learned words / streak / today), 30-week **calendar heatmap** (real `/api/stats/daily?days=230`, warm gold/orange levels), 14-day new-vs-review bar chart, ability overview (real summary), weekly history list; original date timeline moved into a lower collapsible `<details>` (123 days). |
| `/tutorials` | Unchanged logic; workshop shell/backdrop carries over. |
| `/essay` | Unchanged logic; workshop shell/backdrop carries over. |
| `/pronounce` | Unchanged logic; workshop shell/backdrop carries over. |
| `/test`, `/image-review` | Debug pages unchanged (version bumps only). |

## 3. Art assets — replaced / generated / used

All files under `backend/frontend/assets/art/`; manifest: `backend/frontend/assets/art/ASSET_MANIFEST.md` (copy `docs/ASSET_MANIFEST.md`).

| Asset | Status in V2.0 | Where used |
|---|---|---|
| `mascot/mascot-driver.png` | generated earlier; kept | homepage mascot |
| `mascot/mascot-avatar.png` | head crop of driver (character-consistent) | sidebar brand, study art strip |
| `mascot/mascot-study.png` | **new separately generated studying-at-desk pose** (distinct SHA, watermark strip cropped) | study queue panel |
| `mascot/mascot-encouragement.png` | **new separately generated thumbs-up pose** (distinct SHA) | weekly arena hero |
| `backgrounds/bg-home-workshop.webp` | recropped + Lanczos exported to **2560×1440** | homepage scene + default inner backdrop |
| `backgrounds/bg-study-room.webp` | 2560×1440 | `/study`, `/practice`, `/wrongs`, `/history`, `/ability` backdrop |
| `backgrounds/bg-vocab-library.webp` | 2560×1440 | `/vocab`, `/tutorials`, `/essay` backdrop |
| `backgrounds/bg-weekly-arena.webp` | 2560×1440 | `/weekly` backdrop + hero |
| `backgrounds/bg-weekly-result.webp` | 2560×1440 | weekly report view |
| `illustrations/ability-workshop.png` | generated, alpha | ability hero + page-head |
| `illustrations/practice-workshop.png` | generated, alpha | practice hall intro; no longer a vocab fallback |
| `illustrations/achievement-hall.png` | generated, alpha | reserve (not rendered in a page) |
| `illustrations/wrongs-archive.png` | generated, alpha | `/wrongs` page-head |
| `empty-states/empty-words.png`, `empty-history.png` | generated, alpha | reserve/empty-state inventory (not shown while data exists) |
| `branding/vocaflash-logo.svg` | hand-authored SVG | reserve brand asset |
| `decorations/*-sheet.png` | generated sprite sheets, alpha | reserve decoration assets |

Mascot SHA-256 values are now all distinct (`driver 33be16…`, `study d31c3d…`, `encouragement a378fa…`, `avatar 68ab39…`). Backgrounds are now 2560×1440 but are **Lanczos-upscaled from the 1344×724 generated sources** after removing the bottom watermark strip; they are not native 2560×1440 renders.

## 4. Removed files

None deleted in V2.0. Old hand-drawn `workshop/*.svg` and legacy CSS layers remain; no dead-file removal was performed because a full CSS dependency consolidation was not completed (see unresolved).

## 5. Test & browser verification

- `node --check` on `app.js`, `index.js`, `ability.js`, `history.js`, `practice.js`, `weekly.js`, `wrongs.js`, `study.js`, `vocab.js`, `workshop.js` → all OK.
- `pytest tests/test_workshop_ui.py tests/test_frontend_security.py tests/test_practice.py tests/test_study.py tests/test_weekly.py tests/test_ability_modes.py tests/test_v3_ability.py -q` → **176 passed, 2 skipped (68.15s)**.
- `test_workshop_ui.py` now has 6 checks covering art assets, distinct mascot hashes, `/ability` route & nav, history heatmap, practice hall, weekly hero, wrongs list-first, vocab image_url.
- Browser (Chromium via Hermes harness, real server 127.0.0.1:8301; active study on DB copy):
  - Home 1456×819: h1=1, docH=819, no overflow, 0 JS errors, 0 targets <24px. Home 1672×941: docH=941, no overflow.
  - `/ability` 1456/390: h1=1, no errors, no overflow; weak-dimension tabs fetch and re-render real rows (meaning → recall verified). docH 1325 desktop.
  - `/practice` hall: docH=819, no overflow; click 完形填空 → tabs appear, 24 cloze sections listed (original flow intact).
  - `/history`: docH=862, no overflow; warm 30-week heatmap visible, 14-day bars, ability bars, weekly list; lower `按日期查看学习明细（123 天）` collapsible.
  - `/weekly`: h1 每周竞技场, hero with real next-open status, mascot not overlapping text, no errors, no overflow; docH 1782 with history/remediation below.
  - `/wrongs`: 38 wrong cards, 0 open initially, clicking first summary opens exactly 1 detail, no errors, no overflow.
  - `/vocab`: 24 cards, 20 original images, 18 loaded in viewport (rest lazy), 0 broken; 4 no-image words show letter tile.
  - Active study (DB copy): 4 judgement buttons one row 93×67, bottom 715/819, scrollH=819, queue shows real new/review + mascot, advanced block is `<details>` closed by default, flipping card does not open it, no errors.
  - Mobile 390×844 for `/ability /practice /history /weekly /wrongs`: all h1=1, no horizontal overflow, 0 targets <24px; screenshots `m-*-390.png`.
- Full 7-minute `pytest tests/` was **not re-run after V2.0**. Earlier full run baseline remains 655 passed / 2 failed (stale collect tests, fixed → 27 passed) / 2 skipped.

## 6. Homepage screenshot comparison

Files: `docs/visual/reconstruction/home-side-by-side.png`, `home-overlay.png`, `home-diff.png`, `contact-sheet.png`, `home-1456x819.png`, `home-1672x941.png`, `home-390x844.png`, plus each route and mobile captures.

Same 1672×941 reference vs actual: **MAE 58.45 / 255, 64.3% pixels differ by >40**. Structural order/proportions remain aligned (sidebar, plaque, ring progress, mascot+CTA, tasks, 4 abilities, achievements, todo, arena, history strip); art style, mascot maturity (still rounder, teal goggles/outfit vs reference brown goggles and red flag), lighting and composition differ. **No pixel match / MAE ≤18 target achieved; not claimed.**

## 7. Unresolved defects / honest limits

1. **Art fidelity / MAE:** 58.45 vs target ≤18; mascot still rounder and teal-accented rather than the reference's stocky adult brown-goggle cat with red flag; scenes remain a mix of harbor, indoor study/library and purple stage rather than one unified port-workshop world. No image-to-image reference locking was available (only text-to-image via existing Zhipu key).
2. **Background resolution:** 2560×1440 files are Lanczos-upscaled from 1344×724 generated images (watermark strip cropped); sharpness is interpolated, not native high-res.
3. **Ability trend curve:** summary API has no per-dimension time series; page shows real delayed-retention windows (24h/7d/30d) and current ability bars rather than fabricating a trend curve. `/ability/weak` real list is shown.
4. **Mascot identity across new poses:** study/encouragement are independently generated with the same text description; faces/outfits are close but not pixel-identical to driver (study wears goggles over eyes; helmet variants).
5. **Reserve assets still not surfaced:** `vocaflash-logo.svg`, `achievement-hall.png`, `empty-words.png`, `empty-history.png`, decoration/badge sprite sheets remain in manifest but are not rendered in production chrome (history has real data; no empty state visible).
6. **Vocab image coverage:** 20/24 first-page cards show original images; 4 have no approved `image_url` in any deck and show letter tiles. Missing files do not 404 in normal flow; no generated art used as word pictures.
7. **CSS consolidation not completed:** legacy `app.css / ui-system / app-theme / design-system / ui-moments / animal-island / island-bg / workshop` layers and `!important` overrides still stack; new rules were appended in `workshop.css` rather than fully merged. No dependency-graph deletion was performed.
8. **Study layout:** focus mode still hides sidebar/topbar (reference shows chrome); card has some blank vertical space after folding details; right-side word illustration is inside the card, not a separate right column.
9. **Weekly hero** is a real status/CTA hero but its CTA shows “查看历史与规则” on non-open weeks; countdown is textual next-open date, not live seconds.
10. **Full pytest suite** not re-run after V2 (see §5).

## 8. Acceptance checklist (V2.0)

| Criterion | Status |
|---|---|
| Complete audit of latest project | PASS (route/CSS/JS/API/DB/assets + supplied audit) |
| Homepage rebuilt against reference | PARTIAL — layout/order aligned; art/MAE not at target (58.45) |
| Unified mascot identity | PARTIAL — same brown/orange goggle cat family; new distinct poses; still not reference-exact |
| Workshop backgrounds usable | PASS locally, 2560×1440 interpolated, watermark strip removed |
| Page images load | PASS for art assets and vocab originals; 0 broken in checks |
| Vocabulary image path fixed | PASS (`image_url` / `/wordimg`, API fallback across decks) |
| Vocab has meaningful independent pictures | PASS where approved image exists; neutral letter tile otherwise |
| `/ability` independent route | PASS (200, real APIs, nav, mobile) |
| `/practice` training hall | PASS (7 modules + original flows) |
| `/weekly` arena hero | PASS (hero + real status/CTA; rules unchanged) |
| `/wrongs` archive list-first | PASS (collapsed list, expand detail) |
| `/history` real heatmap + stats | PASS (30-week heatmap, stats, bars, ability, weekly) |
| `/study` professional core operations | PASS (4 buttons, queue, collapsed advanced block, keyboard/click preserved) |
| `/tutorials`, `/essay`, `/pronounce` preserved | PASS (logic untouched; unified shell) |
| Unified CSS design system | PARTIAL — tokens/components shared, legacy layers remain |
| Business logic & data preserved | PASS — no DB schema/FSRS/queue/API changes; only deck list adds `image_url` |
| All pages run + screenshots | PASS (all routes + mobile captured) |
| Home overlay comparison | PASS (MAE 58.45, disclosed) |
| Full automated regression | PARTIAL — 176 passed/2 skipped targeted; full 7-min suite not re-run |
| Mobile adaptation | PASS (390/320 earlier + 390 on new pages, 0 overflow, 0 small targets) |
| Final ZIP extract & start | PASS (verified; see packaging note; DB/.env/.venv excluded) |
| Final report honest & complete | PASS (this file + CHANGE_REPORT.md + docs) |

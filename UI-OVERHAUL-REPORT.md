# UI-OVERHAUL-REPORT

> Date: 2026-12-10 · Target: `backend/frontend/` · Spec: `IMPLEMENTATION-MASTER-PROMPT.md`,
> `DESIGN-SYSTEM.md`, `UI-REDESIGN-SPECIFICATION.md`, `UI-UX-AUDIT.md`.
> **Status: PARTIAL — foundations + global Lamp layer shipped; full page-by-page restructure not finished.**

## 1. What changed (by phase)

### Phase 0 — Baseline harness (done earlier)
- `backend/research/ui-harness/` Playwright capture, pixel gate, DB-copy launcher; committed as `ec4609d`.
- Baseline screenshots are git-ignored and were not re-captured in this pass.

### Phase 1a — Mechanical CSS move (CH-01, committed)
- `app.css` (2,813) + `ui-system.css` (307) + `app-theme.css` (824) concatenated byte-for-byte into
  `assets/css/90-legacy.css`; `battle-ui.css` moved. Entry `assets/css/app.css` imports layers.
- Font URLs adjusted `../fonts/`.

### Phase 1b/4 — Tokens (Lamp palette)
- `00-tokens.css`: dark/sakura/tech/gold token blocks from DESIGN-SYSTEM §2; legacy aliases
  (`--bg`, `--panel*`, `--text/--dim/--faint`, `--accent*`, `--ok/--danger/--warn`, radii, fonts).
- Load order: legacy → tokens → base/layout/components/pages, so the Lamp values win without `!important`.
- `theme.set()` now updates `meta[name=theme-color]` to the real background of each theme.
- Early theme script + `<meta name="theme-color">` inserted into all 10 product pages (dev pages untouched).

### Phase 2/3 — Shell & interaction (partial)
- Skip link (`跳到主要内容`), `<main id="app" tabindex="-1">`, `#vfLive` polite live region on every page.
- Nav: `aria-label="主导航"` / `主导航（底部）`, `aria-current="page"`, sound button `aria-pressed`,
  appearance button `aria-haspopup="dialog"`.
- Global keydown: Enter/Space activate `div[role="button"][tabindex]`; Escape closes `.modal-mask`.
- New CSS layers: `10-base.css` (focus ring, 15px body, 12px minimum classes, sr-only, reduced motion),
  `20-layout.css` (70rem container, gutters, nav, 4 breakpoints), `30-components.css`
  (buttons/cards/chips/fields/dialog/toast/progress/flashcard/pills), `40-pages.css` (home/study/ability/…).

### Phase 5 — Pages (partial)
- Home: `<h1>` greeting, dashboard grid (`l-dashboard` equivalent via `.ws-grid`), Lamp today card,
  quick links as action rows, plan strip (delayed/weak) added earlier.
- Study entry: mode picker moved above the fold with flex `order` (verified 390×844 and 1440×900),
  standard study visually dominant (amber tint), cards restyled.
- Ability: page `<h1>能力图谱` added; stat cards restyled.
- All pages receive the Lamp palette, typography, focus ring, nav and form/button/card styling globally.

## 2. Verification run

| Check | Result |
|---|---|
| Token contrast (`scripts/ui_contrast.py`) | **PASS** — all themes, text/text-2/text-3/accent-text on bg+s1..s3 ≥ 4.5; accent-ink 8.23–10.0; border-input ≥ 3.19 |
| Themes × pages | dark/sakura/tech/gold × `/`, `/study`, `/ability`: correct background, one `<h1>`, no horizontal overflow |
| Widths | 320 / 390 / 768 / 1280 on `/` and `/study`: no horizontal overflow |
| Study mode picker above fold | 390×844: top 301px, visible; 1440×900: top 278px, visible |
| Backend tests | not re-run in this pass (frontend only); last full run 524 passed / 2 skipped |
| Playwright pixel/network parity | **not run** — baseline dir absent; network parity not compared |

## 3. Deviations from the prompt (explicit)

1. **No self-hosted Inter / Source Serif 4.** No font files were downloaded or subset; UI uses the
   system stack, headword falls back to Georgia/Songti. Glyph coverage/IPA check not done.
2. **No `assets/ui/kit.js`.** No `VF.dialog` / `VF.state` / native `<dialog>` migration.
   Five hand-rolled dialogs remain; Escape close and focus return are only partially handled (Escape yes).
3. **All 12 pages not restructured.** Practice, tutorials, essay, wrongs, vocab, history, pronounce,
   flashcards and battle received the global Lamp skin only; their markup/ARIA/page layouts were not rebuilt
   to the page specifications.
4. **33 `div[role="button"]` remain** (study mode cards, vocab cards, etc.). They are keyboard-operable via the
   global handler but are still not native buttons.
5. **70 legacy font-size declarations below 12px remain** in `90-legacy.css`; only `.fs10/.fs11/.fs12/.fs13`
   are overridden. Token lint is therefore red.
6. **Inline styles and `!important` remain** in legacy CSS/JS; not migrated.
7. **No before/after screenshots, network parity or content-parity evidence**; no real-phone, NVDA,
   Firefox/Safari pass.
8. **`90-legacy.css` not emptied**; aliases not removed.

## 4. Not implemented (needs more work)
- Phases 3 and 5 in full (component kit, dialogs, tabs/menus, all page layouts, flashcards/battle).
- Fonts + glyph verification + CLS measurement.
- Automated lint gates, Playwright flows H-1…N-3, contrast sampling of rendered nodes.
- D1/D2/D3 remain untouched (as instructed) and are restated in `FINAL_KNOWN_LIMITATIONS.md`.

## 5. Owner decisions required
- Ship fonts (adds ~200 KB) vs system stack.
- Whether to accept the partial Lamp skin or commission the full page-by-page rebuild.

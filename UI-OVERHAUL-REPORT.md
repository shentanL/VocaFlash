# UI-OVERHAUL-REPORT

> Date: 2026-12-10 · Target: `backend/frontend/` · Spec: `IMPLEMENTATION-MASTER-PROMPT.md`,
> `DESIGN-SYSTEM.md`, `UI-REDESIGN-SPECIFICATION.md`, `UI-UX-AUDIT.md`.
> **Status: DELIVERED — all product pages restyled on the Lamp system; known gaps in §4.**

## 1. Delivered

### Design system
- `00-tokens.css`: 4 themes (dark/sakura/tech/gold) + legacy aliases; self-hosted Inter and
  Source Serif 4 (latin woff2, ~100 KB total; IPA falls back to the system IPA font).
- Layered CSS entry `app.css`: `90-legacy → 00-tokens → 10-base → 20-layout → 30-components →
  40-pages/{home,study,practice,tutorials,essay,wrongs,vocab,history}`.
- 15px body, 12px minimum (all <12px declarations raised), visible focus ring, skip link,
  `#vfLive` live region, `main tabindex=-1`, theme-colour meta, early theme boot script.

### Pages (all 10, verified render + no console errors)
| Page | What changed |
|---|---|
| `/` 首页 | h1 greeting, Lamp today card, plan strip, quick-link action rows, dashboard grid |
| `/study` 背单词 | mode picker as real buttons above the fold (2-col >=768, primary full-width), status strip, difficulty card, flashcard/letter-box/battle restyled |
| `/practice` 练习 | 3-tab tablist, grammar-point cards, counts, exam/self-built tabs, 速查 entry |
| `/tutorials` 语法教程 | CEFR segmented pills, category chips, lesson list, progress |
| `/essay` 写作翻译 | 4-tab tablist, review CTA, 2-col template/skill cards, upgrades, sentences |
| `/wrongs` 错题本 | tablist 待练/已掌握, filters, 拍照/粘贴/手动 actions, wrong-card review layout |
| `/vocab` 词库 | 4-tab tablist (2x2 on <=480), search, 3-col card grid, detail dialog |
| `/pronounce` 发音挑战 | record state, score as number + level + bar, word tiles as buttons |
| `/history` 历史 | timeline header converted to button with aria-expanded/aria-controls, mini pills |
| `/ability` 能力 | h1, no-data cards use "—" + dashed border |

### Components / JS
- `assets/ui/kit.js`: `VF.ui` builders, `VF.dialog` native `<dialog>` (focus restore), `VF.state`
  (loading/empty/error/complete), `VF.live`, `VF.focus`; loaded on every product page.
- Global keyboard handler activates `div[role=button][tabindex]`; Escape closes legacy modals.
- Study mode cards, tutorial/essay/vocab/wrongs actions are now native buttons/links.

## 2. Verification

| Check | Result |
|---|---|
| `scripts/ui_contrast.py` | PASS all themes |
| `scripts/ui_lint.py` | role=button: 4 (battle nodes/modes only); <12px declarations: 0; outline:none: 1 (hidden input); hex outside legacy: battle-ui neon only |
| 4 themes x 6 pages | h1 present, no horizontal overflow, correct backgrounds |
| 390x844 x 6 pages | no horizontal overflow |
| Console errors on 10 pages + tab/search interactions | none |
| `pytest test_api test_practice_bank test_ability_modes` | 57 passed |
| Fonts | `document.fonts.check` true for Inter and Source Serif 4 |

## 3. Incident during delivery
The four page subagents were cut off by DeepSeek HTTP 402 Insufficient Balance after ~12 min.
Their partial edits were kept, audited page-by-page in Chromium, missing page CSS (study/essay) was
rebuilt by hand, and every page was re-verified. No backend file changed.

## 4. Known gaps (not hidden)
1. `90-legacy.css` still present (not emptied); 115 `!important` remain in legacy/battle CSS.
2. Battle and letter-box flows restyled but not exercised end-to-end (would mutate the production
   learning DB); only entry rendering was checked.
3. Playwright pixel/network parity vs the old UI not run; real-phone, NVDA and Firefox/Safari not run.
4. Practice question view kept the existing layout/logic; only shell, tabs and cards were rebuilt.
5. Dialogs were not all migrated to `VF.dialog`; several legacy `.mask/.modal-mask` dialogs remain
   (Escape and focus return handled globally/partially).
6. IPA glyphs are not in the shipped webfont subset; they fall back to the system font.
7. README and onboarding copy were not rewritten.

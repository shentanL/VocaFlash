# VocaFlash Study Studio — Complete Subsystem Redesign Report

Date: 2027-01-01 · Scope: `/study` subsystem only · Engine/API/DB: untouched

## 1. Information architecture

The study landing page (`renderEntry`) is now a three-block **Study Studio** at 1456×819 with **zero page scroll** (`docH = 819`):

1. **Primary learning panel (~65% width)** — selected deck, today's target (new + review), pending-queue count, deck progress bar, large orange `开始学习` CTA with double chevron, pending/resume zone, compact deck switcher.
2. **Side panel (`今日安排`)** — compact daily rhythm card, 21-day plan summary, study overview (word cloud collapsed to keep viewport short).
3. **Grouped mode selector** below (3 columns on desktop):
   - 核心学习: 标准学习 (primary) + 拼写训练 (半盲/全盲 chips).
   - 语言应用: 句子翻译 + 固定搭配.
   - 巩固与挑战: 睡前巩固 (night styled) + 热血打字.

## 2. Redesigned views

| View | Treatment |
|---|---|
| Study Studio entry | New `ss-*` layout, compact stats from real `/api/stats/due`, `/api/stats/level`, deck data; 6 mode cards; all old modes and counts preserved. |
| Pending / resume | `#pendingZone` kept inside main panel; `继续上次` / resume flow untouched; test entry renders real local resume button. |
| Standard flashcard front | Warm paper card, 44–50px headword, 17px IPA, real word image or neutral workshop fallback, example-guess block; supporting queue column with mascot; no giant mascot. |
| Standard flashcard back | Chinese meaning first, one example + translation, then collapsible `展开更多` details (collocations / word forms / affix / derivatives / related / confusables / phonemes); word-image optional. |
| Judgement area | Existing 4 backend judgements (1 忘记了 / 2 很费力 / 3 正常想起 / 4 轻松) with original colors; keyboard: Space flip, 1–4 answer, L play, Esc exit confirmation; duplicate guard via existing `answering`. |
| Exit confirmation | `confirmExitStudy()` standalone modal (退出学习？继续学习 / 退出), used by `退出` button and Esc; preserves progress and returns to Studio. |
| Mobile workspace | Queue hidden by default, `学习队列` pill toggles a fixed drawer (`ssQueueToggle`); rate buttons 2×2; no horizontal overflow at 390. |
| Spelling | Existing `renderSpellSession` logic untouched; new scoped focused styling (warm card, large phonetics, illustration, hint chips, large input/check button, slow/listen/example controls). Half-blind / blind remains locked. |
| Sentence translation | Scoped styles for mode selection (2 cards), active question (20px prompt, 112px textarea, word hints, submit), feedback, history and mistake views; existing grading/idempotent submit untouched. |
| Fixed phrases | Scoped typography for phrase front/back, progress bars, example and judgement; all existing data/recording untouched. |
| Bedtime consolidation | `body.study-bedtime` night theme (dark indigo background, dark card surfaces, cream text, reduced brightness of rate controls); scheduling/API untouched. |
| Battle / campaign | Existing battle setup, difficulty cards, campaign map (12 levels, chapters, stars) and battle screens retained; focus-page scoping; campaign entry now enters focus mode. Battle rules and FSRS writes untouched. |
| Completion / results | Existing celebrate / finishTranslate / weekly result views preserved; completion cards styled within scoped stylesheet. |

## 3. Files modified / added / removed

- **Modified** `backend/frontend/assets/study.js` — new `renderEntry` markup (all original IDs preserved), real stats fill (`studioTarget/New/Rev/Due/Pct/Level`), `study-studio-page` / `study-focus-page` / `study-bedtime` classes, standalone `confirmExitStudy`, quit buttons use confirmation, mobile queue toggle binding, keyboard shortcut listener, chip click `stopPropagation`, URL `mode=bedtime` support, campaign focus.
- **Modified** `backend/frontend/study.html` — loads scoped `study-studio.css` (only this page); `study.js` version `20270101b1`.
- **Added** `backend/frontend/assets/study-studio.css` — single scoped stylesheet for the subsystem (entry, focus workspace, spelling, translation, phrase, bedtime, battle, completion, mobile).
- **Added** `backend/tests/test_study_studio.py` — 5 static regression tests (stylesheet isolation, entry IDs/groups, preserved logic/APIs, shortcuts/safe exit/mobile drawer/bedtime, image fallback).
- **Added** `docs/visual/reconstruction/study-studio/` screenshots (see §6).
- **Removed** none.

Other pages (`/`, `/vocab`, `/ability`, `/practice`, `/weekly`, `/wrongs`, `/history`, `/tutorials`, `/essay`, `/pronounce`) were not edited; the new CSS loads only on `/study` and every rule is scoped under `.study-studio-page`, `.study-focus-page` or `body.study-bedtime`.

## 4. Assets and API/behaviour preservation

- No new images generated; reuses approved mechanical-cat avatar/study mascot and study-room background. The active card shows the real semantic word image when present, otherwise a neutral workshop fallback — mascot is not substituted for word pictures.
- No backend/API/DB/schema/FSRS/queue/session/spelling/blind/translation-grading/phrase/dictation/bedtime/campaign/battle-rule changes. All data comes from existing real endpoints; no fabricated stats.

## 5. Automated tests

- `pytest tests/test_study.py tests/test_study_studio.py tests/test_workshop_ui.py tests/test_frontend_security.py -q` → **101 passed, 1 skipped (46.75s)**.
- `node --check assets/study.js` → OK.
- Browser verification (real app + DB copy for write interactions; production DB untouched):
  - Studio entry 1456×819: `h1=1`, `docH=819`, no overflow, 0 JS errors, 6 mode cards, real deck `学习池 · 二轮合并`, target `50 张`, 0 targets <24px. 1672×941 and 390×844 captured, no overflow, 0 errors.
  - Standard active: focus class, queue `新词 1 / 复习 15 / 本轮卡片 16`, progress `1 / 16`; Space → flipped true, `.fc-more` present, rate buttons `89.5px ×4`; key `1` → next card `2 / 16`, flipped reset; no errors.
  - Esc → modal `退出学习？| 已答进度会保留，下次可继续。| 继续学习 | 退出`; clicking 退出 returns to Studio with no errors (DB copy).
  - Translation: mode select 2 cards (`句子翻译`), active `英译汉 · 1 / 5` with prompt and input; no errors.
  - Phrase: `固定搭配`, 20 groups, real progress 370/496, 75%, error 0.
  - Bedtime: `study-bedtime` true, card background gradient `rgb(58,54,82)→rgb(45,42,66)`, word color `rgb(246,237,221)`.
  - Spelling: `spellCard` + `spellInput` present, half-blind hint `s`, real word `saw`, no errors.
  - Battle: entry `热血打字` setup with difficulty cards; campaign map `闯关地图`, 12 nodes, 4 chapters, real progress 1/12; no errors.
  - Mobile 390: no overflow, queue toggle visible, drawer opens/closes (`display:block`, label 收起学习队列), rate buttons `repeat(2, minmax(0,1fr))`, headword 36px.

## 6. Screenshot evidence (`docs/visual/reconstruction/study-studio/`)

Captured (13):
`study-studio-1456x819.png`, `study-studio-1672x941.png` (reconstruction root), `study-studio-390x844.png`, `studio-pending-1456x819.png`, `flash-front-1456x819.png`, `flash-back-1456x819.png`, `exit-confirm-1456x819.png`, `spelling-active-1456x819.png`, `translate-select-1456x819.png`, `translate-active-1456x819.png`, `phrase-1456x819.png`, `bedtime-1456x819.png`, `battle-setup-1456x819.png`, `campaign-map-1456x819.png`, `mobile-flash-390x844.png`, `mobile-queue-drawer-390x844.png`.

Not captured as separate screenshots in this round (views verified through source/automated tests, not visually evidenced): spelling setup as separate screen (entry chip + active verified), spelling feedback, translation feedback/history/mistake detail, session completion, buff selection, battle active/result, loading/empty/error states, 375×812 / 320px sweeps. This is an honest gap against the 25-screenshot checklist.

## 7. Known limitations

1. **Screenshot checklist incomplete**: 25 listed subviews were not all captured; missing ones listed in §6.
2. **Entry height**: 1456×819 fits exactly (`docH=819`); 1672×941 also fits; mobile entry scrolls normally (docH 2106 at 390). Side-panel overview hides the word-chip cloud to protect viewport height; full detail remains reachable via `/history`.
3. **Phrase / translation / dictation / battle**: these flows received scoped visual styling and preserved logic, not full DOM rewrites; their older internal layouts (progress strips, card structures) remain largely intact.
4. **Campaign focus**: campaign map retains the site nav in the captured body class (`study-focus-page` without `focus`); battle setup also keeps nav by existing design. Active battle focus behavior was not altered.
5. **Screenshots were taken with the test DB copy** for write interactions (session, exit, spelling, bedtime); production DB `vocabflash.db` was not mutated. The live production service was restored and verified `/api/health`.
6. **Not re-run**: full 7-minute pytest suite; targeted study/UI/security suites passed (101 passed, 1 skipped).
7. **Study Studio entry** uses `study-studio.css` loaded only on `study.html`; legacy global study rules remain in `workshop.css` and may still influence focus styling where this stylesheet does not override.

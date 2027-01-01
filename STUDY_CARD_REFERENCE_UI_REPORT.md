# Standard Vocabulary Study Screen — Reference-Locked Reconstruction Report

Date: 2027-01-01 · Scope: active standard flashcard screen only (`/study` normal session)

## 1. Reference note

The task text describes the newly supplied screenshot in detail, but **no new image file was present in the workspace attachments/native-inputs** at implementation time (the latest native-input image folders are from 08:27, the earlier V2 review set). Implementation therefore follows the written specification in §1–§8 literally: 76%/24% desktop columns, 62%/38% card interior, 4:3 image region 190px wide, compact header + progress row, independent queue panel, four coloured judgement buttons, fixed geometry. A direct pixel comparison against the new reference image could not be performed; all acceptance checks below are measured against the written numeric spec.

## 2. Implemented layout

### A. Top header
`标准学习` title with orange book icon and blue `新词学习` mode pill on the left; real streak flame and existing `退出` button on the right. No fabricated currency/points added.

### B. Progress row
Mode label (新词学习 / 睡前巩固), horizontal orange progress bar (`#pFill`), real current/total (`#pText`), compact `标准学习` mode pill. Existing progress/session logic untouched.

### C. Two-column workspace
`.ss-workspace` = `minmax(0, 76fr) minmax(220px, 24fr)` with 16px gap. Measured at 1456×819: card 1018px wide (x=22..1040), queue 322px (x=1056..1378); queue is `position: sticky` inside its own column and never overlaps or pushes the card. Below 1100px queue narrows; ≤760px the queue is hidden behind the existing `学习队列` drawer toggle.

### D. Main card (fixed geometry, 62/38)
`.fc.ss-wordcard` fixed **430px** desktop height, `grid-template-columns: 62% 38%`, border-radius 22px, warm paper gradient, brown frame/shadow. Left column (`ss-card-left`):
- Front: headword 48px (largest text), IPA + round audio button, POS badge, new/review tag, recall instruction, existing example-guess block (`#fcEx`).
- Back: headword + POS + IPA/audio, core Chinese meaning + existing countability/plural/multiclass badges, one primary example + Chinese translation, and the existing `展开更多` details block (collocations / word forms / affix / derived / confusables / phonemes).
- Gate cards (`spell_required`) keep the original 先拼后翻 spelling gate inside the same left region; gate listen button ID preserved.

Right column (`ss-card-right`):
- Fixed 4:3 image container **190×143px** desktop (`aspect-ratio: 4/3`, `object-fit: contain`, `object-position: center`).
- Image is `c.image_url || c.front_image_url` (original approved `/wordimg/{id}.jpg`); loading reserves exact box; onerror adds `noimg` and removes broken `<img>`, showing `暂无配图` with a camera outline icon; missing URL shows same placeholder; never mascot, never generic art.
- Buttons below image: real `词卡详情` → existing `openWordCard(word)` modal; `收藏` → existing `POST /api/words/collect`.
- Both front and back share the same right column and 430px card height; flip only toggles `.fc-front` / `.fc-back` display, never card geometry or button positions.

### E. Queue panel
独立 `学习队列` panel: `新词`, `复习`, `弱词` (real count from loaded weakWords; 0 if none) with semantic dots, `本轮卡片` total, and a separate `词库来源` block showing the real selected deck name and source line (e.g. `专升本核心 · 中考 + 专升本核心 · 二轮合并`).

### F. Judgement buttons
Equal-width four-button row (measured 247px each at 1456): red `未能想起` (q=1), orange `模糊想起` (q=2), teal `正常想起` (q=4), purple `已掌握` (q=5), each with shortcut hint `1`–`4`. Underlying `data-q` values and FSRS/semantics unchanged. Buttons keep the same grid position in front and back states (front uses grid + visibility hidden instead of block stacking), so flipping causes no movement.

## 3. Responsive

| Viewport | Card | Queue | Overflow / errors |
|---|---|---|---|
| 1456×819 | 1018×430, columns 62/38, image 190×143, docH=819 | 322px sticky | none / 0 |
| 1672×941 | 1018×430, docH=941 | 322px | none / 0 |
| 390×844 | 366×500 (fixed both states), image 128×96 stacked under text | drawer below | none / 0 |
| 320×720 | 296×520 (fixed both states), image 108×81 | drawer | none / 0 |

Mobile keeps the headword at 34–38px; the image moves below the text rather than shrinking the word; touch controls ≥36px except compact labels. Queue opens via bottom `学习队列` drawer.

## 4. Business-logic preservation

- No changes to FSRS/SQLite/queue/session answering/flip/listen/audio/favourite/wallet logic.
- `backend/app/db.py` `word_lookup` now returns the real `image_url` (additive SELECT column + response field) so that review cards can restore their original image **after flipping**, preserving the existing anti-peek design (backend still withholds `image_url` from review card payload before answer). New cards receive `image_url` directly and render the original image in both states.
- Keyboard shortcuts from the Study Studio round remain: Space flip, 1–4 judgement, L pronunciation, Esc exit confirmation.

## 5. QA fixture (deterministic, word `abandon`)

`backend/frontend/qa/study-card-fixture.html` (served at `/static/qa/study-card-fixture.html`, not linked from production pages) uses the actual database record `word_id 35320` — word `abandon`, phonetic `ə'bændən`, meaning `n. 放任；狂热；v. 遗弃；放弃`, real example + translation, real image `/wordimg/35320.jpg` (496px source). Query `?state=front|back|noimg|loading|error` selects the state; nothing about the card is hardcoded into production JS.

Measured geometry at 1456×819 across states (identical):

| state | card [x,y,w,h] | image box | rate row | queue | docH |
|---|---|---|---|---|---|
| front (image) | 22,174,1018,430 | 751,282,190,143 | 22,614,1018,64 | 1056,174,322,280 | 819 |
| back (image) | same | same | same | same | 819 |
| no image | same | same | same | same | 819 |
| loading | same | same | same | same | 819 |
| error (404) | same | same | same | same | 819 |

Front/back card heights also match at 390 (366×500 both) and 320 (296×520 both); zero horizontal overflow and zero JS errors in all fixture states.

## 6. Files modified / added

- `backend/frontend/assets/study.js` — new active standard card markup (header, progress row, 76/24 workspace, 62/38 fixed card, right image panel, detail/favourite wiring, new queue/source panel, reference judgement labels); `cardPosOf`, `imgPanelHtml`, `renderSidePanel`; `sizeCard` no-op for `.ss-wordcard`; post-flip review image lookup; gate listen binding fix; all original IDs/APIs preserved.
- `backend/frontend/assets/study-studio.css` — appended scoped reference-locked stylesheet section (only loaded by `study.html`).
- `backend/frontend/study.html` — version bump `study.js`/`study-studio.css` to `20270101b2`.
- `backend/frontend/qa/study-card-fixture.html` — new QA fixture (not production logic).
- `backend/app/db.py` — `word_lookup` returns `image_url` (additive).
- `backend/tests/test_study_card_reference.py` — new 5-test static regression suite.
- `backend/tests/test_study_studio.py`, `tests/test_workshop_ui.py` — updated stale assertions for new card.
- `docs/visual/reconstruction/study-ref/` — QA screenshots.
- No files removed. No other page edited.

## 7. Automated tests

- `pytest test_study_card_reference + test_study_studio + test_study + test_frontend_security + test_workshop_ui + test_word_tools` → **117 passed, 1 skipped** (run before final assertion fix); final targeted `test_study_studio + test_study_card_reference` → **10 passed**. No backend test regressions found.
- `node --check assets/study.js` → OK.
- Browser verified real `/study` flow on DB copy: active card renders `wonder`; `词卡详情` opens real lookup modal (`wonder 'wʌndə`, 真题出现 12 次, n. 惊奇…); `收藏` → `已收藏` disabled; Space flip shows back word + fetched original image `loaded`; key `1` advances to `2 / 16` `observe`; Esc opens exit confirmation; 0 JS errors.

## 8. Screenshot evidence (`docs/visual/reconstruction/study-ref/`)

`qa-front-1456x819.png`, `qa-back-1456x819.png`, `qa-noimg-1456x819.png`, `qa-loading-1456x819.png`, `qa-error-1456x819.png`, `qa-front-1672x941.png`, `qa-back-1672x941.png`, `qa-front-390x844.png`, `qa-back-390x844.png`, `qa-front-320.png`, `qa-back-320.png`, `active-back-1456x819.png` (real app session).

## 9. Known limitations

1. The new reference screenshot file was not present in the workspace; comparison is against the written layout spec, not pixel-level against the image.
2. Review cards (`is_new=false`) intentionally still hide their image before flip (existing anti-peek protection); front shows `暂无配图` until flip, then the real original image is fetched via lookup and displayed. New cards show original image on both states. This is the only deliberate deviation from “image visible in both states”.
3. POS badge is derived from the meaning prefix / word_forms when the card payload has no explicit `pos` field.
4. 1672 fixture card remains 1018px wide because wrap max-width is capped at 1400px; the reference 1672 screenshot may expect a wider card — not verified without the screenshot.
5. Mobile card uses a fixed 500/520px height to guarantee equal geometry; very long example translations scroll inside the left column.
6. Full 7-minute pytest suite was not re-run after this change; targeted suites passed.

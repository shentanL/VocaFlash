# VocaFlash

**A proper little English-learning workbench for the Zhejiang top-up degree exam — built to be used every day, not just admired once.**

VocaFlash is a single-user, offline-first vocabulary and exam trainer. It started life as a flashcard app for the Zhejiang top-up degree English paper and has grown into a full study system: spaced repetition, adaptive word selection, four skill dimensions, delayed recall checks, real past-paper practice, and a reading trainer. The interface is deliberately quiet — dark by default, no emoji, no clutter — so you can crack on with the work.

Everything runs on your own machine. No accounts, no cloud, no subscription. Your learning history stays in a local SQLite file.

---

## What it actually does

| Area | The nitty-gritty |
|---|---|
| **Vocabulary** | 11,809 words across three decks: middle-school exam, top-up degree and CET-4. Phonetics, meanings, example sentences, memory hooks, word families and exam-frequency data are all bundled offline. |
| **Spaced repetition** | FSRS scheduling, with a separate mastery state machine (`learning → consolidating → long_term`). Only formal reviews move the schedule; practice and testing never muck about with it. |
| **Daily queue** | A single quota engine: 30 new + 70 review words a day for the top-up deck, 50 cards a round. Old-word recall slots, due reviews, weak-word boosts and fill-ins are all explained card by card (`selection_reason`). |
| **Four skill dimensions** | Meaning recognition, active recall, spelling, and context. Each is scored on its own — spotting a word is not the same as producing it, and the app never pretends otherwise. |
| **Training modes** | Straight meaning quizzes, polysemy, part of speech, synonym discrimination, word-form changes, and real exam cloze questions. All generated from genuine local data, never invented on the fly. |
| **Delayed recall** | 24-hour, 7-day and 30-day checks are scheduled when a word is first learnt. Untested items are not counted as wrong, and they are certainly not counted as mastered. |
| **Reading** | 103 real Zhejiang past-paper passages (527 questions). Answers are marked server-side. Wrong answers can be tagged with a cause (vocabulary, syntax, locating detail, inference, and so on) — by you, not guessed by the app. |
| **Practice** | 1,173 grammar questions across 30 topics, plus 44 past papers (206 sections, 1,739 questions). Broken questions are repaired or explicitly disabled; no quietly wrong answer keys. |
| **Daily centre** | One honest list of what is left today: new words, due reviews, delayed checks, weak words, reading and mistakes — split into must-do and optional. |
| **Themes** | Four: dark, sakura, tech, rose gold. Responsive from 320 px upwards. |

---

## The learning loop

```
study → answer → FSRS + mastery + ability events
      → weak-word analysis → targeted practice
      → weak words re-enter the daily queue (small, capped, never touching FSRS)
      → delayed checks at 24h / 7d / 30d
      → reading and exam practice feed the same ability record
```

That is the whole idea: record what actually happened, use it to choose what comes next, and keep the evidence separate from the guesswork. Where the app does not have enough data, it says so instead of inventing a number.

---

## Quick start

```bash
cd backend
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8301
```

Then open <http://127.0.0.1:8301/>. API docs live at `/docs`.

On Windows you can simply double-click `start_hidden.vbs` (starts quietly and opens the browser) or `start.bat`. `stop.bat` shuts it down.

The database is created and migrated automatically on first run. Nothing needs setting up by hand.

### Optional: AI explanations

Copy `backend/.env.example` to `backend/.env` and add a DeepSeek key:

```bash
DEEPSEEK_API_KEY=your-key-here
```

If your network uses an intercepting proxy, keep TLS verification on and point at the proxy's CA file instead of disabling it:

```bash
VOCAFLASH_CA_BUNDLE=C:\certs\corp-ca.pem
```

Without a key the app still works — word explanations fall back to the local dictionary, and reading explanations simply say they are unavailable. No feature in the core learning loop depends on AI.

---

## Pages

| Route | What's there |
|---|---|
| `/` | Today's session, countdown, learning path, quick links |
| `/study` | Standard study, micro-session, spelling drill, bedtime and morning reviews |
| `/practice` | Grammar by topic, past papers by paper/section, your own imported questions |
| `/ability` | Today's plan, four-dimension scores, delayed checks, training, reading |
| `/tutorials` | 28 grammar tutorials with card-style lessons and exercises |
| `/essay` | Writing templates, translation technique, sentence upgrades, AI marking |
| `/wrongs` | Mistakes collected automatically, with re-practice and photo import |
| `/vocab` | Dictionary lookup, saved words, exam frequency, word families |
| `/history` | Day-by-day study record and cumulative totals |

---

## Data, honestly

- **11,809 words** in the database; 11,717 in the offline word lists.
- **1,173 grammar questions**, including 111 merged from the tutorial exercises.
- **44 past papers, 206 sections, 1,739 questions** — Zhejiang 2012–2025, Shandong 2011–2024, Jilin 2022–2025.
- **103 reading passages, 527 questions**, all from real papers.
- **777 delayed checks** backfilled from first-learn dates; 411 already due.
- Answers and explanations are kept apart. Where the original material had no explanation, the app does not make one up and call it official.

A data audit (`python scripts/audit_data.py`) checks daily totals against individual answers; it currently reports `error=0 warn=0`. A backup/restore check (`python scripts/backup_restore_check.py`) copies the database, restores it, and compares every table — `identical=true`.

---

## Testing

```bash
cd backend
.venv\Scripts\python -m pytest tests -q
```

Latest full run: **524 passed, 2 skipped**. That covers scheduling, quotas, queue composition, mastery, delayed checks, four-dimension scoring, reading explanations, bank integrity, concurrency and idempotency, plus the existing API surface.

Other checks:

```bash
.venv\Scripts\python scripts\audit_data.py          # data consistency
.venv\Scripts\python scripts\e2e_smoke.py           # pages + key APIs
.venv\Scripts\python scripts\perf_check.py --n 20   # P50/P95/P99
.venv\Scripts\python scripts\backup_restore_check.py
.venv\Scripts\python scripts\security_check.py
```

---

## Engineering notes

- SQLite in WAL mode, one connection guarded by a lock. This is a personal desktop app, not a multi-user server.
- Schema changes are idempotent: `CREATE TABLE IF NOT EXISTS`, guarded `ALTER TABLE`, backfills that preserve old rows.
- Every card can explain itself: which pool it came from, why it was picked, whether it is a formal review, and whether it is a weak-word boost.
- Training and delayed checks write `ability_events`, never `review_state`. A test enforces this.
- The statistics endpoint uses a window function plus an index; a 30-second TTL cache keeps repeat calls at a few milliseconds.
- Secrets never enter the repository. `security_check.py` scans for keys and tracked `.env`/database files.

---

## What this is not

This is not a commercial product and it is not finished in every conceivable sense. A few things are deliberately out of scope or still waiting on real time and real people:

- 30-day retention has **no mature sample yet**; the mechanism is in place, the evidence is not.
- Reading explanations are AI drafts with verified quotations, clearly labelled as drafts. They are not official answer keys and have not been human-reviewed in bulk.
- Listening practice uses TTS, not a licensed fixed audio corpus.
- The browser end-to-end suite is a smoke test plus manual checking, not a full Playwright pipeline.
- There is no installer; it runs from the repository.

Those limits are written down properly in `FINAL_KNOWN_LIMITATIONS.md` rather than swept under the carpet.

---

## A note on the name

"VocaFlash" is just a working title — a bit of a mouthful, but it does what it says on the tin: vocabulary, quickly, without a lot of fuss.

Built for one very determined learner, and shared in case it is useful to another.

---

## Mechanical Cartoon Workshop — 2027-01-01 reconstruction

- Default UI theme: `workshop` (Cartoon Mechanical Workshop); legacy `light` / `dark` themes remain selectable in 设置与主题.
- New generated art lives in `backend/frontend/assets/art/` with manifest `docs/ASSET_MANIFEST.md` (mascot, 5 backgrounds, 4 illustrations, 2 empty states, logo, 2 sprite sheets). Old hand-drawn `assets/workshop/*.svg` files are kept as fallback.
- Every product page loads `assets/workshop/workshop.css` last and tags `body[data-ws-page]`; the home dashboard reads real APIs (`/api/stats/overview`, `/api/today/plan`, `/api/ability/summary`, `/api/weekly/status`, `/api/stats/level`, `/api/stats/streak`) and never hardcodes reference numbers.
- Active study uses the existing focus mode; four judgement buttons render in one row with red/orange/teal/purple semantics, and a right-side session queue shows real new/review counts.
- Quality evidence: `FINAL_VISUAL_QA_REPORT.md`, `CHANGE_REPORT.md`, `docs/visual/reconstruction/` (all-route screenshots + reference side-by-side/overlay/diff).
- Known limits are listed in `FINAL_VISUAL_QA_REPORT.md` §7 (art fidelity, 1344×724 backgrounds, reused mascot poses, some reserve assets, 404 wordimg fallbacks, legacy CSS not fully consolidated).

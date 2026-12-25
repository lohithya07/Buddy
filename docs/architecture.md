# Budget Buddy — Architecture

This document explains how the Phase 1–5 build is put together and why.

## 1. System overview

```
┌─────────────────────────────────────────────────────────────────────┐
│  Browser — React 18 + Vite (single page app)                        │
│  pages: Welcome · Dashboard · AddExpense · Transactions ·           │
│         Insights (Money Mirror) · Settings                          │
│  services/api.js is the only module that talks to the network       │
└───────────────────────────────┬─────────────────────────────────────┘
                                │  JSON over /api  (Vite dev proxy → :8000)
┌───────────────────────────────▼─────────────────────────────────────┐
│  FastAPI (backend/app)                                              │
│                                                                     │
│  routes/          HTTP layer + validation of category & date        │
│    transactions   CRUD, bulk, clear                                 │
│    analytics      summary, insights                                 │
│    ai             parse, transcribe                                 │
│    categories     list                                              │
│    demo           seed synthetic data                               │
│                                                                     │
│  schemas/         pydantic models (amount, description, dates)      │
│  services/        ai_parser.py ──► sarvam.py (Sarvam-105B, Saaras)  │
│                   └─► local_parser.py (offline rules)               │
│                   demo_data.py                                      │
│  analytics/       calculations.py  (pure functions, paise ints)     │
│                   insights.py      (Money Mirror text)              │
│  database/db.py   sqlite3, schema, seeding                          │
└───────────────────────────────┬─────────────────────────────────────┘
                                │
                       SQLite file: backend/data/budget_buddy.db
```

## 2. Data model

```sql
categories (id, name UNIQUE, sort_order)
transactions (
  id INTEGER PRIMARY KEY,
  description TEXT NOT NULL,
  amount_paise INTEGER NOT NULL CHECK (amount_paise > 0),
  category TEXT NOT NULL REFERENCES categories(name) ON UPDATE CASCADE,
  occurred_on TEXT NOT NULL,          -- YYYY-MM-DD in the user's local timezone
  created_at TEXT NOT NULL,           -- ISO 8601 UTC
  source TEXT NOT NULL                -- manual | ai | voice | demo
)
preferences (key PRIMARY KEY, value)

-- Phase 5
goals (
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL,
  target_paise INTEGER NOT NULL CHECK (target_paise > 0),
  saved_paise INTEGER NOT NULL DEFAULT 0 CHECK (saved_paise >= 0),
  target_date TEXT,                    -- nullable YYYY-MM-DD
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
)
budgets (
  category TEXT PRIMARY KEY REFERENCES categories(name) ON UPDATE CASCADE,
  amount_paise INTEGER NOT NULL CHECK (amount_paise > 0),
  updated_at TEXT NOT NULL
)
```

Phase 5 additions:

- **goals** — a manual goal tracker. `saved_paise` only changes through
  `POST /api/goals/{id}/contribute`; nothing is linked to a bank or moves on its own.
  `remaining` and `progress_pct` are derived on read, not stored.
- **budgets** — one monthly plan per category (`category` is the primary key, so a `PUT`
  replaces the plan). Reality is the calendar month so far: no per-month rows are stored, the
  comparison is always computed for the current month. If you later want history per month, add a
  `month` column and change the primary key to `(category, month)`.

Decisions:

- **Money is integer paise.** `amount_paise` avoids floating-point rounding; the API accepts and
  returns rupees (as JSON numbers) and converts with `Decimal` and ROUND_HALF_UP in
  `schemas/transaction.py`.
- **The date is the day it happened, not a timestamp.** `occurred_on` is a local calendar date in
  `APP_TIMEZONE` (Asia/Kolkata by default), so “today” and “this week” match the user's day.
  `created_at` keeps the exact moment the record was made.
- **Category is a foreign key to a small table** seeded with the eight blueprint categories. The
  API accepts any case and stores the canonical name; unknown categories are rejected with the
  allowed list.
- **`source`** records how the expense arrived (manual form, AI parse, voice, demo seed) and is
  shown as a small “demo” tag in the list.

## 3. Request flows

### 3.1 Add expense (Talk-to-Track)

```
User types "I spent ₹50 on breakfast, ₹30 on bus fare and ₹60 on snacks."
   │
   ▼ POST /api/ai/parse {text, provider:"auto"}
get_settings().sarvam_configured ?
   ├─ no  → local_parser.parse_expenses(text)          source="local-rules", notice=…
   └─ yes → ai_parser.parse_with_sarvam(text)          source="sarvam", model="sarvam-105b"
             │  chat completion: system prompt demands JSON only
             │  reply → strip fences → json.loads
             │  validate each item in Python: amount 0 < x ≤ 1e7, description non-empty,
             │  category mapped to allowed list, otherwise → "unclear"
             ▼
{items:[{description, amount, category}], unclear:[{text, reason}], source, model, notice}
   │
   ▼ Confirmation screen (editable rows, category select, date, remove)
   │  POST /api/transactions/bulk {items, source}
   │  one DB transaction: all rows saved or none
   ▼
Toast "Saved 3 expenses · ₹140" [Undo]  → DELETE /api/transactions/{id} for each created id
```

Sarvam errors (bad key, quota, timeout) return **502 with the provider's own status and message**
as `detail`; the UI shows it and offers “Try the offline parser instead” (same endpoint with
`provider:"local"`). Nothing is ever saved without confirmation.

### 3.2 Voice

```
Browser MediaRecorder → Blob (webm) → POST /api/ai/transcribe (multipart)
   ├─ no key → 503 with a message telling the user to add SARVAM_API_KEY
   └─ key    → POST https://api.sarvam.ai/speech-to-text (saaras:v4, mode=transcribe)
               → {transcript} → placed in the text box → normal parse flow
```

The recording is capped at 10 MB and the clip should be ≤ 30 s (Saaras REST limit; longer audio
needs the batch API, which is not wired up).

### 3.3 Dashboard summary

`GET /api/analytics/summary?days=14` loads all transactions once and computes in Python:

- `totals`: all_time, today, this_week (last 7 days), this_month (calendar month to date), range
- `week`: this week total, previous week total, `change_pct` (null when last week is empty)
- `by_category`: amount, count, share, largest first (for the selected range)
- `daily`: one zero-filled entry per day for the range (drives the bar chart)
- `recent`: last 5 transactions

### 3.4 Money Mirror

`GET /api/analytics/insights` → `analytics/insights.py: build_insights(rows, today)`.
Each insight is a dict with `id`, `type` (`recurring` | `change` | `positive` | `empty`),
`title`, `detail`, `why_it_matters`, `metric`, `evidence_transaction_ids` and `evidence`
(full transaction objects, capped at 30). Rules are documented in `docs/features.md`.

The insight text is built with Python string templates from calculated numbers. **No language
model writes a number.** The AI layer is used only to turn a sentence into structured items.

### 3.5 Phase 5 calculations

**Plan vs Reality** — `analytics/planning.py: build_plan_vs_reality(rows, today, budgets)`

```
month_start = today.replace(day=1)
spent(category) = sum of this month's records in that category
status = over      if spent > planned
         near      if spent >= 0.8 * planned
         on_track  otherwise
```

Rows sort over → near → on track, then by share. Categories with spending but no plan come back
under `unplanned`. Totals cover planned categories only.

**What-If** — `analytics/whatif.py: simulate(rows, today, category, change_per_week, weeks)`

```
window_start   = max(today - 27 days, first record date)
span_weeks     = (today - window_start + 1) / 7
baseline_weekly = round(total in window / span_weeks)        # integer paise
projected_weekly = max(0, baseline_weekly + change)          # capped flag if negative
difference      = (projected_weekly - baseline_weekly) * weeks
```

Everything is computed in integer paise; the response includes the basis (start, end, days,
weeks, total) and a fixed disclaimer string.

**Weekly reflection** — `analytics/reflection.py: build_reflection(rows, today, budgets)`

It reuses `build_insights()` for the change / repeated / positive sections (same rules, same
evidence) and adds two things:

- `most_frequent`: category with the most records in the last 7 days (ties → higher amount),
  with the matching transactions as evidence.
- `opportunity`: the first that applies —
  1. a plan already over → “You are ₹X over your Food plan” (action: `plan`)
  2. the top repeated expense → a weekly limit ~20% lower than the average so far this month
     (action: `whatif`)
  3. a category at ≥ 40% of the week → set a plan for it (action: `plan`)
  4. “set a plan for your biggest category”, or “nothing to reflect on yet” when there are no
     records.

**Goals** — `routes/goals.py`. `saved`, `remaining`, `progress_pct` (capped at 100) and
`achieved` are derived from `target_paise` and `saved_paise` in `_row_to_goal`. Achieved goals sort
last in the list.

## 4. Design decisions

| Decision | Why |
| --- | --- |
| Python calculates, AI understands | Guarantees that every figure is reproducible from the database; the blueprint's central engineering rule |
| Offline parser fallback | The app is fully usable without an API key; the source and a notice are shown on screen so the user always knows which parser ran |
| Validation in `schemas/` + route-level category/date checks | pydantic handles shape; the DB lookup decides what a valid category or date is. `RequestValidationError` is rewritten to one readable sentence |
| Integer paise | No float drift in totals or shares |
| “This week” = last 7 days, “last week” = the 7 days before | Always a full window, no half-empty week on a Monday; easy to explain |
| One SQLite connection per request, `check_same_thread=False` | FastAPI may run the sync dependency and the endpoint on different threadpool threads; one connection is still used by one request at a time |
| All-or-nothing bulk create | A confirmation screen that says “3 expenses” must not save 2 |
| Demo seed refuses when data exists (409) | Real records are never mixed with synthetic ones |
| `vite.config.js` proxies `/api` in dev **and** preview | One origin in the browser; no CORS configuration needed for local use |
| Build stamp in the sidebar and Settings | You can always tell which build you are looking at |

## 5. Configuration

| Env var | Default | Meaning |
| --- | --- | --- |
| `SARVAM_API_KEY` | empty | Enables Sarvam parsing and voice. Empty = offline parser, voice disabled |
| `SARVAM_BASE_URL` | `https://api.sarvam.ai` | API host |
| `SARVAM_CHAT_MODEL` | `sarvam-105b` | Chat model for parsing |
| `SARVAM_STT_MODEL` | `saaras:v4` | Speech-to-text model |
| `SARVAM_TIMEOUT_SECONDS` | `30` | HTTP timeout for chat calls (STT uses at least 60) |
| `DATABASE_PATH` | `backend/data/budget_buddy.db` | SQLite file location |
| `APP_TIMEZONE` | `Asia/Kolkata` | Decides “today”, “this week”, “this month” |
| `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Allowed browser origins |
| `VITE_API_URL` (frontend) | `/api` | Override the API base (e.g. a deployed backend) |
| `VITE_API_PROXY_TARGET` (frontend) | `http://127.0.0.1:8000` | Where the dev/preview proxy sends `/api` |

## 6. Frontend structure

- `App.jsx` — routes and the onboarding gate (`localStorage["budgetbuddy.onboarded"]`).
- `components/Layout.jsx` — desktop sidebar (grouped nav: Menu · Money Mirror · Planning, plus
  Settings; AI status pill; build stamp), mobile header and bottom tab bar; `<Outlet/>` renders
  the page.
- `components/MoneyNav.jsx` — phone-only pill sub-navigation across the five Money Mirror screens
  (Insights, Reflection, What-If, Plan, Goals), shown because the bottom tab bar has one “Mirror”
  tab.
- `pages/` — one file per screen. Each page owns its loading, error and empty states.
  `Insights`, `Reflection`, `WhatIf`, `Plan`, `Goals` are the Phase 5 screens.
- `components/ReflectionCard.jsx` — one Weekly reflection section (label, title, detail,
  supporting records, optional next-step link).
- `services/api.js` — fetch wrapper; turns any backend `detail` into an `Error` the page can show.
- `components/Toast.jsx` — global toast with an optional action button (used for Undo).
- `theme.js` — category colour + icon per category, insight badge styles.
- `index.css` — the whole design system: tokens, layout, components, responsive rules, motion
  (with `prefers-reduced-motion` support).

Responsive behaviour: above 980 px the sidebar is shown; below it, the sidebar is replaced by the
mobile header and a fixed bottom tab bar with a raised “+” button. The add-expense confirmation
rows reflow to two columns on phones.

## 7. Error handling

| Situation | What the user sees |
| --- | --- |
| Backend not running | “Could not reach the Budget Buddy server. Is the backend running on port 8000?” with a retry button |
| Validation error (amount 0, future date, unknown category) | 422 with a single readable sentence |
| Sarvam error | 502 with the provider status and message + “Try the offline parser instead” |
| No API key on voice | 503 explaining to add `SARVAM_API_KEY`; text entry still works |
| Empty recording / silence | 422 with a short message |
| Demo seed with existing data | 409 with an explanation |
| Missing transaction | 404 “Transaction not found.” |

## 8. Known limits of this build

- Single user, no authentication; CORS is open only to localhost origins.
- Voice is one short clip (≤ 30 s), browser must support `MediaRecorder`.
- No pagination beyond `limit`/`offset` with a “Load more” button.
- Insights use template text, not generated prose (by design, for now).
- The weekly reflection is computed live; no weekly snapshot is stored, so past weeks are not
  kept as they were at the time.
- Plans are for the current month only; there is no per-month plan history.
- What-If is arithmetic on a recent average; it does not model irregular months.
- The frontend bundle is ~620 kB (Recharts is the bulk); code splitting is a Phase 6 task.

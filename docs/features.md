# Budget Buddy — Feature reference (Phase 1–5 build)

Status legend: **Built** = working in this build · **Preview** = partially built · **Not yet** =
later phase.

## Module 1 — Talk-to-Track · Built

| Input | Endpoint | Behaviour |
| --- | --- | --- |
| Text | `POST /api/ai/parse` | Sarvam-105B (JSON extraction) when `SARVAM_API_KEY` is set, otherwise the offline rule parser |
| Voice | `POST /api/ai/transcribe` | Saaras v4 via browser `MediaRecorder`; transcript is placed in the text box and parsed automatically |

- The confirmation screen shows every extracted row with editable description, amount, category
  and date, a remove button, and the total to save.
- Parts of a sentence that cannot be read are listed under “I need a little more detail” — the
  parser never guesses an amount.
- Saving is all-or-nothing (`POST /api/transactions/bulk`); the toast offers **Undo** for 9 s.
- `source` is stored as `manual`, `ai`, `voice` or `demo` so you can tell how an expense arrived.

Offline parser coverage (tested): `₹50`, `Rs. 50`, `50 rupees`, `50/-`, bare numbers with a
description, several expenses per sentence separated by commas / “and” / “then” / semicolons,
ignores numbers that are not prices (“at 8 pm”, “2 kg”, “50%”), category from keywords, and
rejects amounts above ₹1 crore.

## Module 2 — Smart Categorisation · Built

Eight default categories: Food, Transport, Education, Shopping, Entertainment, Healthcare, Bills,
Other. Each has a colour and an icon (`frontend/src/theme.js`). Categories are editable on the
confirmation screen, in the records list, and can be filtered in the records list. Unknown
categories are rejected by the API with the allowed list.

## Module 3 — Smart Dashboard · Built

`GET /api/analytics/summary?days=14` → `pages/Dashboard.jsx`

- Hero: spent this week (last 7 days) with change vs last week (or “no records last week to
  compare”), plus today and this month.
- Stat cards: today, this month, total recorded.
- 14-day bar chart (Recharts) with today highlighted in mint and a custom tooltip.
- “Where it went”: category split with share, count and amount.
- Money Mirror preview: the top insight with a link to the full page.
- Recent expenses: last five records.
- Empty state when nothing is recorded, with “Add your first expense” and “Load demo data”.

## Module 4 — Ask Your Money · Not yet

Planned for Phase 5/6: answers must come from calculated database results. The analytics
functions it will call already exist.

## Module 5 — Explainable Money Mirror · Built

`GET /api/analytics/insights` → `pages/Insights.jsx`

Each card has: what happened (title), the numbers (detail), why it might matter, and
“Show supporting records” with the exact transactions.

| Insight | Rule | Example from the demo data |
| --- | --- | --- |
| Repeated expense | Same description on ≥ 3 distinct days this month and ≥ ₹100 in total | “Lunch in canteen” on 5 different days in December — 5 times, ₹450 |
| Change this week | Biggest category increase vs the previous 7 days (or new spending in a category with nothing last week) | Transport up ₹200: ₹290 this week vs ₹90 last week (about 222% more) |
| Positive note | A category that went down (or had zero spending this week) → else ≥ 2 no-spend days → else spending spread over ≥ 3 categories | “No Bills spending this week — nothing in the last 7 days, against ₹299 the week before” |
| Limited data | Fewer than 3 records anywhere → `limited_data: true` and a banner | Shown on the dashboard preview and the Money Mirror page |
| Empty | No records | One “Nothing to reflect on yet” card |

Evidence is capped at 30 transactions per insight. Every number in the text comes from
`analytics/calculations.py`; templates live in `analytics/insights.py`.

### Plan vs Reality · Built

`GET /api/budgets` → `pages/Plan.jsx`

- One monthly plan per category: `PUT /api/budgets/{category}` (upsert), `DELETE` to remove.
- Reality = the calendar month so far (1st → today, app timezone).
- Each row: planned, spent, remaining (negative = over), share of plan, record count and a status:
  `on_track` (under 80% of the plan used) · `near` (80–100%) · `over` (above the plan).
- Summary strip: total planned, recorded so far, left / over.
- Categories with spending but no plan are listed as chips — one click pre-fills the form.
- Over-plan rows sort first.

### Weekly Reflection · Built

`GET /api/analytics/reflection` → `pages/Reflection.jsx`

| Section | Rule |
| --- | --- |
| Most frequent category | Category with the most records in the last 7 days (ties → higher amount), with evidence |
| Biggest change | Same change insight as Money Mirror (biggest category increase, or new spending) |
| Repeated expenses | Same recurring rule as Money Mirror (≥ 3 days this month, ≥ ₹100) |
| Positive observation | A category that went down → ≥ 2 no-spend days → spending spread over ≥ 3 categories → “your week is on record” |
| One opportunity | Picked in this order: a plan that is already over (links to Plan) → a small weekly limit on the top repeated expense, ~20% lower (links to What-If) → a category taking 40%+ of the week (links to Plan) → “set a plan for your biggest category” |

The reflection is computed live from the current records (no stored weekly snapshot yet). The
week strip shows this week vs last week and the percentage change.

## Module 6 — Savings Goals · Built

`/api/goals` → `pages/Goals.jsx`

- Create a goal: name, target (₹), optional target date (today or later).
- Add savings: `POST /api/goals/{id}/contribute` increases the saved amount. Progress is exactly
  what the user records — nothing is linked to a bank account or moves on its own.
- Each card: saved of target, progress bar, remaining (or “Goal reached”), % badge, target date.
- Edit name / target / date; delete with confirmation. Achieved goals sort last.
- Rules: target > 0 and ≤ ₹1 crore; saved cannot pass ₹1 crore; target date cannot be in the past.

## Module 7 — What-If Simulator · Built

`POST /api/analytics/whatif` → `pages/WhatIf.jsx`

- Inputs: category (or all spending), direction (spend less / spend more), amount per week, and a
  period of 1–52 weeks (chips for 1, 2, 4, 8, 12 plus a number box).
- Baseline: average weekly spending over the last up to 28 days — or since the first record, if
  the history is shorter. The response reports the exact basis (days, weeks, total).
- Result: `projected weekly = baseline + change` (never below ₹0; `capped: true` when it would
  go negative), `projected total = projected weekly × weeks`, `difference = projected − baseline`.
- Every result carries a disclaimer: “This is a hypothetical calculation, not a prediction or a
  guaranteed saving.” The UI labels the card “Hypothetical result”.
- Recalculates automatically ~300 ms after any input change; a stale response can never overwrite
  a newer one.
- Validation: unknown category → 422; weeks outside 1–52 → 422; |change| above ₹10,00,000 → 422.

## Module 8 — Multilingual · Not yet

English only. The Settings page shows Telugu as “Coming later” rather than pretending it works.

## Module 9 — Privacy and User Control · Built

- Review, edit, delete one record, clear everything (with a confirmation dialog).
- Settings → AI status shows which parser is active and the model names.
- Settings → Privacy explains what is stored, what is sent to Sarvam (only the sentence you type)
  and that this is a single-user local build.
- No bank credentials or payment details anywhere; demo data is synthetic and the seed endpoint
  refuses to run when real records exist.

## Experience details

| Detail | Where |
| --- | --- |
| Quick add (always one click away) | Sidebar, mobile tab bar centre button, dashboard header |
| Undo after save | Toast action; deletes the transactions just created |
| Smart clarification | `unclear[]` from the parser shown as a warning list |
| Transparent AI | Source line on the confirmation card + notice when the offline parser is used |
| Loading states | Skeletons on Dashboard, Insights and Records |
| Error states | Banner with the message and a retry action on every page |
| Empty states | Dashboard, Records, Money Mirror |
| Accessibility | Labels on every input, `aria-label` on icon buttons, focus-visible outlines, `aria-live` toast, keyboard Escape closes dialogs, reduced-motion support |
| Responsive | Sidebar ≥ 980 px (grouped: Menu · Money Mirror · Planning); mobile header + bottom tab bar below; Money Mirror sub-nav pills on phones; 360 px tested |
| Build stamp | Sidebar footer and Settings → About |
| Design system | `frontend/src/index.css`: navy `#17233D`, lavender `#8B82D9`, mint `#B7E4D0`, off-white `#F7F8FC`, ink `#252B3A` |

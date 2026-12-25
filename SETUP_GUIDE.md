# Budget Buddy — Step-by-step setup guide

This guide takes you from the zip file to a running app on your own laptop, in about ten minutes.
It assumes no prior setup beyond Python and Node.js being installed.

What you get: a React + Vite frontend, a FastAPI backend with SQLite, expense tracking (add by
typing a sentence, confirm, edit, delete, undo), a dashboard with real charts, analytics, the
Money Mirror insights page, a Weekly Reflection, Plan vs Reality (monthly plans per category),
the What-If simulator and Savings Goals. Sarvam AI parsing is wired in; without a key the
built-in offline parser is used instead.

---

## 0. What you need

| Tool | Version | Check |
| --- | --- | --- |
| Python | 3.11 or newer | `python --version` (Windows may need `python` or `py`) |
| Node.js | 18 or newer | `node --version` |
| npm | comes with Node | `npm --version` |

No database server, no Docker, no accounts needed.

---

## 1. Unzip and look around

Unzip `budget-buddy.zip` somewhere simple, e.g. `Documents/budget-buddy`.

```
budget-buddy/
├── backend/     ← FastAPI + SQLite + analytics + AI layer
├── frontend/    ← React + Vite app
├── docs/        ← architecture.md, features.md, screenshots
├── README.md
└── LICENSE
```

Open two terminals (or two tabs) in the `budget-buddy` folder — one for the backend, one for the
frontend.

---

## 2. Start the backend (terminal 1)

**macOS / Linux**

```bash
cd budget-buddy/backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```

**Windows (PowerShell)**

```powershell
cd budget-buddy\backend
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --reload --port 8000
```

(If PowerShell blocks the activate script: `Set-ExecutionPolicy -Scope Process RemoteSigned` and
run it again.)

You should see `Uvicorn running on http://127.0.0.1:8000`. Check two URLs in the browser:

- <http://127.0.0.1:8000/api/health> → `{"status":"ok","version":"0.5.0","ai":{"configured":false,"mode":"local-rules",...}}`
- <http://127.0.0.1:8000/docs> → interactive API documentation

The database file `backend/data/budget_buddy.db` is created automatically on first start. Leave
this terminal running.

---

## 3. Start the frontend (terminal 2)

**macOS / Linux**

```bash
cd budget-buddy/frontend
npm install
npm run dev
```

**Windows** — same commands in PowerShell or cmd.

Open <http://localhost:5173>. The dev server forwards `/api` calls to the backend on port 8000, so
there is nothing else to configure.

---

## 4. First run — a five-minute tour

1. **Welcome screen** appears. Click **Explore demo** to load two weeks of synthetic expenses
   (31 records) — or **Get started** to begin with an empty dashboard.
2. **Dashboard** shows: this week's total with the change vs last week, today / this month / total
   recorded, a 14-day bar chart (today in mint), the category split, the top Money Mirror insight
   and recent expenses.
3. **Add expense** (sidebar, or the purple + on mobile):
   - Type: `I spent ₹50 on breakfast, ₹30 on bus fare and ₹60 on snacks.` and press **Send**.
   - The confirmation card shows three rows: Breakfast ₹50 Food, Bus fare ₹30 Transport,
     Snacks ₹60 Food. Edit any field, remove a row, or press **Confirm & save 3**.
   - A toast appears: **Saved 3 expenses · ₹140 [Undo]**. Click Undo to take it back.
   - Try a sentence with a missing amount, e.g. `I went to the canteen today` — it appears under
     “I need a little more detail” instead of being guessed.
   - **Add manually** opens a plain form (no AI) that saves straight away.
   - **Record voice** needs a Sarvam key (step 6); without one it explains what is missing.
4. **Records**: search, filter by category, edit (pencil) or delete (trash) with a confirmation
   dialog, “Load more” if you have more than 100 records.
5. **Money Mirror**: this week vs last week strip, then insight cards — repeated expenses, the
   biggest change, one positive note. Press **Show supporting records** on any card to see the
   exact transactions behind it.
6. **Settings**: AI status (which parser is active), language, “31 records stored” with **Clear
   all transactions** (asks for confirmation), privacy notes, version and build stamp.
7. **Plan vs Reality** (sidebar → Planning): pick a category (say Food), enter a monthly plan
   like `1000` and press **Save plan**. The row shows ₹spent of ₹planned, a bar, a status badge
   (On track / Close to plan / Over plan) and what is left. Categories with spending but no plan
   appear as chips below — click one to pre-fill the form. Edit (pencil) or remove (trash) a plan.
8. **What-If** (sidebar → Money Mirror → What-If): the page starts with “₹50 less a week for 4
   weeks”. Change the category to Food, set 100, choose 8 weeks — the result card updates as you
   type and shows the baseline, the projected weekly and total, the difference, and the
   disclaimer that this is hypothetical, not a prediction.
9. **Weekly reflection** (sidebar → Money Mirror → Weekly reflection): five cards — most
   frequent category, biggest change, repeated expenses, a positive observation and one
   opportunity (with a button to the What-If simulator or your plans). Each card can show its
   supporting records. With a Food plan of ₹1,000 and the demo data, the opportunity reads
   “You are ₹200 over your Food plan”.
10. **Goals** (sidebar → Planning → Goals): **New goal** → name “New phone”, target 2000, save.
    Then **Add savings** → 500 → the card shows ₹500 of ₹2,000, 25%, ₹1,500 to go. Edit (pencil)
    or delete (trash) a goal.

On a phone-sized screen the sidebar becomes a bottom tab bar with the add button in the middle,
and the five Money Mirror screens get a row of pills (Insights · Reflection · What-If · Plan ·
Goals) under the page title. Try narrowing your browser window to see it.

---

## 5. Run the tests (optional but quick)

```bash
cd budget-buddy/backend
# with the venv active
python -m pytest -q
```

Expected: `77 passed`. Frontend build check:

```bash
cd budget-buddy/frontend
npm run build
```

---

## 6. Turn on Sarvam AI (optional)

The app works fully without it. To use Sarvam-105B for sentence parsing and Saaras v4 for voice:

1. Sign in at <https://dashboard.sarvam.ai> and create an API key.
2. Open `backend/.env` and set:

   ```env
   SARVAM_API_KEY=sk_your_key_here
   SARVAM_CHAT_MODEL=sarvam-105b
   SARVAM_STT_MODEL=saaras:v4
   ```

3. Restart the backend (Ctrl+C in terminal 1, then run `uvicorn app.main:app --reload --port 8000`
   again).
4. Refresh the app. The sidebar pill now says **Sarvam AI · sarvam-105b**, and Settings → AI
   status lists the two models.

What changes with a key:

- Text parsing calls `POST https://api.sarvam.ai/v2/chat/completions` with `sarvam-105b`, asking
  for JSON only. The backend then validates every amount and category in Python; you still confirm
  before saving.
- **Record voice** records a short clip (≤ 30 seconds) and sends it to
  `POST https://api.sarvam.ai/speech-to-text` with `saaras:v4`. The transcript lands in the text
  box and is parsed automatically.
- Only the sentence you typed (or the clip) goes to Sarvam. Your transaction history, totals and
  insights never leave your machine.

If Sarvam returns an error (bad key, no credits, rate limit, timeout), the app shows the
provider's status and message and offers **Try the offline parser instead**.

---

## 7. Running it again later

- Terminal 1: `cd backend` → activate the venv → `uvicorn app.main:app --reload --port 8000`
- Terminal 2: `cd frontend` → `npm run dev`
- Your data stays in `backend/data/budget_buddy.db`. Delete that file to start from zero (or use
  Settings → Clear all transactions to keep the file and empty the records).
- To reset the onboarding screen, clear `budgetbuddy.onboarded` from your browser's local storage
  for localhost:5173 (DevTools → Application → Local Storage).

Optional production-style check:

```bash
cd frontend && npm run build && npm run preview     # http://localhost:4173
```

---

## 8. Troubleshooting

| What you see | What to do |
| --- | --- |
| “Could not reach the Budget Buddy server. Is the backend running on port 8000?” | Start terminal 1 (backend) and reload the page |
| Port 8000 already in use | Run uvicorn with `--port 8001` and set `VITE_API_PROXY_TARGET=http://127.0.0.1:8001` before `npm run dev` |
| Port 5173 in use | Vite picks the next free port automatically; open the URL it prints |
| `python` not found on Windows | Use `py` instead of `python` (for the venv: `py -m venv .venv`) |
| PowerShell refuses `Activate.ps1` | `Set-ExecutionPolicy -Scope Process RemoteSigned`, then activate again |
| Voice button says a Sarvam key is needed | That is expected without `SARVAM_API_KEY`; add the key and restart the backend |
| Recording fails with a permission error | Allow microphone access for localhost in your browser settings |
| “Sarvam API error (401 …)” | The key is wrong or expired — replace it in `backend/.env` and restart |
| “Sarvam API error (402 …)” | The Sarvam account has no credits |
| Chart looks half-drawn for a moment | It is animating in (0.6 s); it settles on its own |
| Dates look like yesterday's | “Today” uses `APP_TIMEZONE` (default Asia/Kolkata) on the backend |

---

## 9. Where things live (for when you keep building)

| I want to change… | Open |
| --- | --- |
| Colours, spacing, layout | `frontend/src/index.css` |
| Category colours and icons | `frontend/src/theme.js` |
| A page | `frontend/src/pages/` |
| API calls | `frontend/src/services/api.js` |
| Validation rules, endpoints | `backend/app/routes/`, `backend/app/schemas/` |
| Totals, recurring detection, week comparison | `backend/app/analytics/calculations.py` |
| Insight wording and rules | `backend/app/analytics/insights.py` |
| Plan vs Reality (plans, status thresholds) | `backend/app/analytics/planning.py` |
| What-If calculation | `backend/app/analytics/whatif.py` |
| Weekly reflection + opportunity rules | `backend/app/analytics/reflection.py` |
| Goals API | `backend/app/routes/goals.py` |
| Offline parser keywords | `backend/app/services/local_parser.py` |
| Sarvam prompt and JSON validation | `backend/app/services/ai_parser.py` |
| Demo data | `backend/app/services/demo_data.py` |

Next phases from the blueprint: **Phase 6** — Ask Buddy (answers computed by the backend),
Telugu interface, accessibility pass, saved weekly snapshots; **Phase 7** — deploy frontend +
backend, set environment variables on the host, record a demo.

When you publish this to GitHub: commit the code, never commit `backend/.env` or
`backend/data/` (both are already in `.gitignore`), and check `git status` before every commit.

---

## 10. Quick checklist before you demo

- [ ] Backend running, `/api/health` shows `status: ok`
- [ ] Frontend loads at <http://localhost:5173>
- [ ] Add an expense from text → confirmation shows correct rows → saved
- [ ] Undo from the toast removes it
- [ ] Dashboard totals match what you added
- [ ] Money Mirror shows at least one insight with supporting records
- [ ] Edit and delete a record
- [ ] Plan vs Reality: save a plan, see spent / remaining / status
- [ ] What-If: change the inputs and see the result and the disclaimer
- [ ] Weekly reflection: five sections, supporting records open
- [ ] Goals: create, add savings, see progress, delete
- [ ] Settings → Clear all works with confirmation
- [ ] Phone-width layout (360 px) shows the bottom tab bar
- [ ] No key visible in the browser (DevTools → Network: no `api-subscription-key` header)

---

## 11. Share a live link with GitHub Codespaces (free, no laptop needed)

The repo includes a dev container (`.devcontainer/`) and a start script, so the whole app — React
frontend, FastAPI backend and SQLite — can run in a GitHub Codespace and be opened from a public
URL. A personal GitHub account includes 120 core-hours and 15 GB Codespaces storage per month.

1. **Push the project to GitHub.** From the `budget-buddy` folder:

   ```bash
   git init
   git add .
   git status          # check: no backend/.env, no backend/data/, no node_modules
   git commit -m "feat: Budget Buddy phase 1-5"
   git branch -M main
   git remote add origin https://github.com/<your-username>/budget-buddy.git
   git push -u origin main
   ```

   Create the empty repository on GitHub first (no README, no .gitignore — this project has its
   own).

2. **Open the repo page → Code → Codespaces → Create codespace on main.** The first start builds
   the dev container and runs `.devcontainer/setup.sh` automatically: it creates
   `backend/.venv`, installs the Python requirements and runs `npm install` (about a minute).

3. **In the Codespace terminal, start the app:**

   ```bash
   bash start-codespace.sh
   ```

   Backend on port 8000, Vite dev server on port 5173, with `/api` proxied to the backend inside
   the same codespace. Leave that terminal running.

4. **Make the link public and share it.** Open the **Ports** tab (bottom panel, next to Terminal).
   The 5173 row is labelled **Budget Buddy app** and is already **Public** (set in
   `devcontainer.json`). Click the forwarded address — it looks like
   `https://your-codespace-name-5173.app.github.dev` — and send that to your brother. Port 8000
   stays private; the frontend reaches the API through the proxy, so he never needs it.

5. **When you are done**, stop the codespace (Codespaces menu → Stop codespace) so it does not
   use your monthly hours. The codespace also stops by itself after 30 minutes of inactivity;
   restart it at <https://github.com/codespaces> and the same URL works again — just run
   `bash start-codespace.sh` once more.

Notes:

- The link is alive only while the codespace is running. That is fine for "look at my project",
  not for a link that must work 24×7 (that is a host like Render — see the README).
- To let the codespace use Sarvam AI: GitHub → Settings → Codespaces → Secrets → new secret
  `SARVAM_API_KEY`, then in the terminal `export SARVAM_API_KEY=sk_...` before
  `bash start-codespace.sh`. Without it the offline parser is used.
- If the Ports tab shows 5173 as Private: right-click the row → **Port Visibility → Public**.
- If the page says “Blocked request. This host is not allowed”: the Vite config from this zip is
  not in the repo — push the latest files (it allows `*.app.github.dev`), or run
  `npm run dev -- --host` from `frontend/`.
- The same two commands work on your own machine: `bash .devcontainer/setup.sh` then
  `bash start-codespace.sh`.

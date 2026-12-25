#!/usr/bin/env bash
# Starts the Budget Buddy backend (:8000) and the Vite dev server (:5173) together.
# Works on your laptop and inside a GitHub Codespace. Ctrl+C stops both.
#
#   bash .devcontainer/setup.sh     # first time only
#   bash start-codespace.sh
set -euo pipefail
cd "$(dirname "$0")"

if [ ! -x backend/.venv/bin/python ]; then
  echo "No backend/.venv yet. Run this first:  bash .devcontainer/setup.sh"
  exit 1
fi

(cd backend && .venv/bin/python -m uvicorn app.main:app --host 0.0.0.0 --port 8000) &
BACKEND_PID=$!
trap 'kill "$BACKEND_PID" 2>/dev/null || true' EXIT INT TERM

echo ""
echo "Backend : http://localhost:8000  (API docs at /docs)"
echo "App     : http://localhost:5173  (in a Codespace: Ports tab → 5173 → open the forwarded URL)"
echo ""

(cd frontend && npm run dev -- --host 0.0.0.0 --port 5173)

#!/usr/bin/env bash
# One-time setup, run automatically when a GitHub Codespace is created
# (postCreateCommand) and safe to run locally.
#
#   bash .devcontainer/setup.sh
#
# Creates backend/.venv, installs the Python requirements, and installs the
# frontend npm packages. Does not touch any database or .env file.
set -euo pipefail
cd "$(dirname "$0")/.."

# A global PIP_USER setting breaks pip inside a virtualenv; make sure it is off.
export PIP_USER=0

echo "→ Backend: creating .venv and installing requirements"
if [ ! -x backend/.venv/bin/python ]; then
  python3 -m venv backend/.venv
fi
backend/.venv/bin/python -m pip install -q --upgrade pip
backend/.venv/bin/python -m pip install -q -r backend/requirements.txt

echo "→ Frontend: installing npm packages"
(cd frontend && npm install --no-audit --no-fund)

echo ""
echo "Done. Start the app with:  bash start-codespace.sh"

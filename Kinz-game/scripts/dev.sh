#!/usr/bin/env bash
# Run API (8001) and Vite (5174) for local Kinz Arcade.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"

cd "$ROOT/backend"
if [[ ! -d .venv ]]; then
  python3 -m venv .venv
  # shellcheck disable=SC1091
  source .venv/bin/activate
  pip install -r requirements.txt
else
  # shellcheck disable=SC1091
  source .venv/bin/activate
fi

export PYTHONPATH=.
uvicorn app.main:app --reload --port 8001 &
API_PID=$!

cd "$ROOT/frontend"
if [[ ! -d node_modules ]]; then
  npm install
fi
npm run dev &
WEB_PID=$!

trap 'kill $API_PID $WEB_PID 2>/dev/null || true' EXIT
echo "API http://127.0.0.1:8001  |  Web http://127.0.0.1:5174  |  demo code KINZDEMO"
wait

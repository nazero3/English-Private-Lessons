#!/usr/bin/env bash
# Start the arcade stack on the VPS loopback. Secrets come from the environment
# (the teacher deploy script loads them from english-tutor-react/.env).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

: "${ARCADE_DOOR_SECRET:?ARCADE_DOOR_SECRET is missing}"
: "${ARCADE_DB_PASSWORD:?ARCADE_DB_PASSWORD is missing}"
: "${ARCADE_PLAY_SECRET:?ARCADE_PLAY_SECRET is missing}"
: "${ARCADE_SERVICE_TOKEN:?ARCADE_SERVICE_TOKEN is missing}"

docker compose -p kinz-arcade -f docker-compose.yml -f docker-compose.prod.yml up -d --build

#!/usr/bin/env bash
# Deploy or update the stack. Run from english-tutor-react/ directory.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"

if [[ ! -f .env ]]; then
  echo "Missing .env — run: scripts/deploy/setup-env.sh"
  exit 1
fi

ensure_env() {
  local key="$1"
  local value="$2"
  if ! grep -q "^${key}=." .env; then
    echo "${key}=${value}" >> .env
  fi
}

# shellcheck disable=SC1091
source .env

# One shared door secret. The arcade refuses play without a ticket signed by it.
ensure_env ARCADE_DOOR_SECRET "$(openssl rand -hex 32)"
ensure_env ARCADE_DB_PASSWORD "$(openssl rand -hex 16)"
ensure_env ARCADE_PLAY_SECRET "$(openssl rand -hex 32)"
ensure_env ARCADE_SERVICE_TOKEN "$(openssl rand -hex 32)"
if ! grep -q "^ARCADE_PUBLIC_URL=." .env && [[ -n "${DOMAIN:-}" ]]; then
  echo "ARCADE_PUBLIC_URL=https://${DOMAIN}/arcade" >> .env
fi

# Pick up the keys just written. Compose also reads this file.
set -a
# shellcheck disable=SC1091
source .env
set +a

# Anyone who reads the public repository could sign in as a manager with these.
# Stop before touching the running stack.
case "${JWT_SECRET:-}" in
  ''|change-me*|dev-secret*)
    echo "JWT_SECRET in .env is missing or is the published example. Set it to: openssl rand -hex 32"
    exit 1
    ;;
esac

COMPOSE_FILES=(-f docker-compose.yml)
if [[ -n "${DOMAIN:-}" ]]; then
  echo "DOMAIN=${DOMAIN} — deploying with Caddy HTTPS"
  COMPOSE_FILES+=(-f docker-compose.prod.yml)
  if [[ -n "${ACME_EMAIL:-}" ]]; then
  export ACME_EMAIL
  fi
  if [[ -n "${CORS_ORIGINS:-}" ]] && [[ "${CORS_ORIGINS}" != *"https://${DOMAIN}"* ]]; then
    echo "Tip: add https://${DOMAIN} to CORS_ORIGINS in .env"
  fi
else
  echo "No DOMAIN set — deploying HTTP on port ${HTTP_PORT:-80} (IP-only mode)"
fi

if [[ -n "${DOMAIN:-}" ]]; then
  docker network inspect kinz-edge >/dev/null 2>&1 || docker network create kinz-edge
fi

docker compose "${COMPOSE_FILES[@]}" up -d --build

echo ""
echo "Waiting for API health..."
healthy=0
for _ in $(seq 1 30); do
  if curl -sf "http://127.0.0.1:${HTTP_PORT:-80}/api/health" >/dev/null 2>&1; then
    echo "Health check OK: http://127.0.0.1:${HTTP_PORT:-80}/api/health"
    healthy=1
    break
  fi
  sleep 2
done

if [[ "$healthy" -ne 1 ]]; then
  echo "Stack started but health check timed out. Check: docker compose logs api nginx"
  exit 1
fi

ARCADE="$(cd "$ROOT/.." && pwd)/Kinz-game"
if [[ -f "$ARCADE/scripts/serve.sh" && -n "${DOMAIN:-}" ]]; then
  # shellcheck disable=SC1091
  set -a
  source .env
  set +a
  echo "Starting Kinz Arcade for ${ARCADE_PUBLIC_URL:-the operations desk}"
  bash "$ARCADE/scripts/serve.sh"
  arcade_ok=0
  for _ in $(seq 1 40); do
    # The public path is the one Operations uses. The loopback port is only a
    # local signal, and a missed host binding must not fail a working arcade.
    if curl -sf --max-time 10 "https://${DOMAIN}/arcade/health" >/dev/null 2>&1; then
      echo "Arcade health OK"
      arcade_ok=1
      break
    fi
    sleep 2
  done
  if [[ "$arcade_ok" -ne 1 ]]; then
    echo "Arcade health check failed. Last response:"
    curl -sS --max-time 15 -D - "https://${DOMAIN}/arcade/health" || true
    echo
    docker compose -p kinz-arcade ps || true
    docker compose -p kinz-arcade logs --tail 80 || true
    exit 1
  fi
  echo "Public arcade health OK"
fi

exit 0

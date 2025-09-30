#!/usr/bin/env bash
set -euo pipefail

# --- Load .env (same dir as this script unless ENV_FILE is set) ---
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ENV_FILE="${ENV_FILE:-${SCRIPT_DIR}/.env}"

if [[ -f "$ENV_FILE" ]]; then
  # Export every var defined in .env (comments/blank lines are fine)
  set -a
  # shellcheck disable=SC1090
  . "$ENV_FILE"
  set +a
else
  echo "⚠️  .env not found at: $ENV_FILE (using defaults)" >&2
fi

# --- Resolve base URL and DB URL ---
BASE="${PUBLIC_BASE:-http://127.0.0.1:8000}"
DB_URL="${DATABASE_URL:-}"

echo "ℹ️  Using PUBLIC_BASE=$BASE"
[[ -n "$DB_URL" ]] && echo "ℹ️  Using DATABASE_URL=$DB_URL" || echo "ℹ️  DATABASE_URL not set"

# --- jq helper (fallback to raw JSON if jq missing) ---
jq_or_cat() {
  if command -v jq >/dev/null 2>&1; then jq .; else cat; fi
}

# --- Endpoints ---
HEALTH="$BASE/api/v1/health"
INFO="$BASE/api/v1/info"
READY="$BASE/api/v1/ready"

echo "▶ health"
curl -sSf --max-time 5 "$HEALTH" | jq_or_cat

echo "▶ info"
curl -sSf --max-time 5 "$INFO" | jq_or_cat

echo "▶ ready (DB check: 200 OK or 503 if DB down)"
CODE="$(curl -sS -o /tmp/ready.json -w "%{http_code}" --max-time 7 "$READY" || true)"
if [[ "$CODE" == "200" || "$CODE" == "503" ]]; then
  cat /tmp/ready.json | jq_or_cat
else
  echo "❌ /ready unexpected HTTP $CODE" >&2
  cat /tmp/ready.json || true
  exit 1
fi

echo "✅ basic smoke passed"

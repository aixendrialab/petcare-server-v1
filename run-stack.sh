#!/usr/bin/env bash
set -euo pipefail

# ----- Load env files -----
for f in ".env" ".dbstack.env"; do
  if [[ -f "$f" ]]; then
    set -a
    # shellcheck disable=SC1090
    source "$f"
    set +a
  fi
done

# ----- Defaults (won't overwrite if already set in env) -----
PG_CONTAINER="${PG_CONTAINER:-docker-postgres-0-1}"
PG_USER="${PG_USER:-postgres}"
PG_DB="${PG_DB:-petcare}"
PG_HOST="${PG_HOST:-127.0.0.1}"
PG_PORT="${PG_PORT:-5432}"
APP_PORT="${APP_PORT:-8001}"
DROP_SCHEMA="${DROP_SCHEMA:-false}"
SEED_FILE="${SEED_FILE:-seed/seed.sql}"

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP_DIR="${ROOT_DIR}"

# Respect PK_DIR from env; fallback to typical locations
if [[ -n "${PK_DIR:-}" && -d "${PK_DIR}" ]]; then
  PK_DIR="$(cd "${PK_DIR}" && pwd)"
else
  for guess in "../product_kernel" "../product_kernel-app"; do
    if [[ -d "${ROOT_DIR}/${guess}" ]]; then
      PK_DIR="$(cd "${ROOT_DIR}/${guess}" && pwd)"
      break
    fi
  done
fi

VENV="${APP_DIR}/.venv"
PY="${VENV}/bin/python"
PIP="${VENV}/bin/pip"
UVICORN="${VENV}/bin/uvicorn"

export PYTHONPATH="${APP_DIR}:${PYTHONPATH:-}"

log() { printf "\n\033[1;36m[RUN]\033[0m %s\n" "$*"; }
die() { printf "\n\033[1;31m[ERR]\033[0m %s\n" "$*" >&2; exit 1; }

require_container() {
  log "Waiting for Postgres (${PG_CONTAINER}) ..."
  for i in {1..60}; do
    if docker exec "${PG_CONTAINER}" pg_isready -U "${PG_USER}" >/dev/null 2>&1; then
      log "Postgres ready."
      return 0
    fi
    sleep 1
  done
  die "Postgres not ready after 60s; check container name/health."
}

# ----- Python/venv -----
log "Ensuring virtualenv ..."
if [[ ! -d "${VENV}" ]]; then
  PYBIN="$(command -v python3.11 || command -v python3 || command -v python)"
  "${PYBIN}" -m venv "${VENV}"
fi
"${PIP}" install --upgrade pip

# ----- App requirements -----
if [[ -f "${APP_DIR}/requirements.txt" ]]; then
  log "Installing requirements.txt ..."
  "${PIP}" install -r "${APP_DIR}/requirements.txt"
fi

# ----- Install product-kernel (editable) -----
if [[ -n "${PK_DIR:-}" && -d "${PK_DIR}" ]]; then
  log "Installing product-kernel in editable mode from ${PK_DIR} ..."
  (cd "${PK_DIR}" && "${PIP}" install -e .)
else
  log "product-kernel directory not found; skipping."
fi

# ----- Ensure ASYNC URL for app (force asyncpg) -----
if [[ "${DATABASE_URL:-}" =~ ^postgresql(\+psycopg2)?:// ]]; then
  export DATABASE_URL="${DATABASE_URL/postgresql/postgresql+asyncpg}"
fi

# ----- Preflight imports -----
log "Verifying imports (product_kernel, app) ..."
"${PY}" - <<'PYCODE'
import importlib
for m in ("product_kernel", "app"):
    try:
        importlib.import_module(m)
        print(f"[OK] import {m}")
    except Exception as e:
        raise SystemExit(f"[FAIL] cannot import {m}: {e}")
PYCODE

# ----- DB migrate / seed -----
require_container

# Build a SYNC URL for Alembic (psycopg2)
if [[ "${DATABASE_URL:-}" =~ ^postgresql\+asyncpg:// ]]; then
  ALEMBIC_URL="${DATABASE_URL/postgresql+asyncpg/postgresql+psycopg2}"
elif [[ "${DATABASE_URL:-}" =~ ^postgresql:// ]]; then
  ALEMBIC_URL="${DATABASE_URL/postgresql/postgresql+psycopg2}"
else
  ALEMBIC_URL="${DATABASE_URL:-}"
fi

# Optional: schema reset
if [[ "${DROP_SCHEMA}" == "true" ]]; then
  log "Resetting database schema 'public' in ${PG_DB} ..."
  docker exec -e PGPASSWORD="${PGPASSWORD:-}" "${PG_CONTAINER}" psql -U "${PG_USER}" -d "${PG_DB}" -v ON_ERROR_STOP=1 -c 'DROP SCHEMA IF EXISTS public CASCADE;'
  docker exec -e PGPASSWORD="${PGPASSWORD:-}" "${PG_CONTAINER}" psql -U "${PG_USER}" -d "${PG_DB}" -v ON_ERROR_STOP=1 -c 'CREATE SCHEMA public;'
  docker exec -e PGPASSWORD="${PGPASSWORD:-}" "${PG_CONTAINER}" psql -U "${PG_USER}" -d "${PG_DB}" -v ON_ERROR_STOP=1 -c 'GRANT ALL ON SCHEMA public TO postgres;'
  docker exec -e PGPASSWORD="${PGPASSWORD:-}" "${PG_CONTAINER}" psql -U "${PG_USER}" -d "${PG_DB}" -v ON_ERROR_STOP=1 -c 'GRANT ALL ON SCHEMA public TO public;'
fi

# Run Alembic migrations
if [[ -d "${APP_DIR}/alembic" ]]; then
  log "Running Alembic migrations ..."
  (cd "${APP_DIR}" && DATABASE_URL="${ALEMBIC_URL}" "${PY}" -m alembic upgrade head)
else
  log "No alembic/ found; skipping migrations."
fi

# Seed data (honor SEED_FILE; support absolute and relative)
SEED_PATH="${SEED_FILE}"
[[ "${SEED_PATH}" != /* ]] && SEED_PATH="${APP_DIR}/${SEED_PATH}"

if [[ -f "${SEED_PATH}" ]]; then
  log "Seeding via container: ${SEED_PATH}"
  docker cp "${SEED_PATH}" "${PG_CONTAINER}:/tmp/seed.sql"
  docker exec -e PGPASSWORD="${PGPASSWORD:-}" "${PG_CONTAINER}" \
    psql -U "${PG_USER}" -d "${PG_DB}" -v ON_ERROR_STOP=1 -f /tmp/seed.sql
else
  log "Seed file not found at ${SEED_PATH}; skipping seed."
fi

# ----- Compile (catch unresolved imports early) -----
log "Compiling Python bytecode for project & tests ..."
if [[ -d "${APP_DIR}/tests" ]]; then
  "${PY}" -m compileall -q "${APP_DIR}" "${APP_DIR}/tests" || die "Compile errors."
else
  "${PY}" -m compileall -q "${APP_DIR}" || die "Compile errors."
fi

# ----- Run tests (optional via RUN_TESTS=1) -----
if [[ -d "${APP_DIR}/tests" ]]; then
  if [[ "${RUN_TESTS:-1}" == "1" ]]; then
    log "Running tests ..."
    set +e
    "${PY}" -m pytest -q
    TEST_RC=$?
    set -e
    if [[ ${TEST_RC} -ne 0 ]]; then
      die "Tests failed. See output above."
    fi
  else
    log "RUN_TESTS disabled; skipping tests."
  fi
else
  log "No tests/ directory; skipping tests."
fi

# ----- Start app -----
log "Starting Uvicorn on :${APP_PORT} ..."
exec "${UVICORN}" app:app --host 0.0.0.0 --port "${APP_PORT}" --reload

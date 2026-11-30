#!/usr/bin/env bash
# Standard Phase 1 verification workflow.
# Runs on the host against Docker-published ports (Mode B connection settings)
# unless HOMEASSIST_SKIP_INTEGRATION=1 is set.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

status=0

# Load non-connection settings/credentials from `.env`.
if [[ -f .env ]]; then
  set -a
  # shellcheck disable=SC1091
  source .env
  set +a
fi

# Host-side integration targets (Mode B). Explicit *_OVERRIDE wins.
export MYSQL_HOST="${MYSQL_HOST_OVERRIDE:-127.0.0.1}"
export MYSQL_PORT="${MYSQL_PORT_OVERRIDE:-3307}"
export REDIS_HOST="${REDIS_HOST_OVERRIDE:-127.0.0.1}"
export REDIS_PORT="${REDIS_PORT_OVERRIDE:-6379}"
export CELERY_BROKER_URL="${CELERY_BROKER_URL_OVERRIDE:-redis://127.0.0.1:6379/1}"
export CELERY_RESULT_BACKEND="${CELERY_RESULT_BACKEND_OVERRIDE:-redis://127.0.0.1:6379/2}"

if [[ -x backend/.venv/Scripts/python ]]; then
  PY_REL=".venv/Scripts/python"
elif [[ -x backend/.venv/bin/python ]]; then
  PY_REL=".venv/bin/python"
else
  PY_REL="python"
fi

echo "==> Frontend lint"
npm run lint || status=1

echo "==> Frontend typecheck"
npm run typecheck || status=1

echo "==> Frontend production builds"
npm run build || status=1

echo "==> Backend lint (ruff)"
(cd backend && $PY_REL -m ruff check app tests) || status=1

echo "==> Backend typecheck (mypy)"
(cd backend && $PY_REL -m mypy app) || status=1

echo "==> Backend pytest (unit + integration)"
(cd backend && $PY_REL -m pytest -v) || status=1

if [[ $status -ne 0 ]]; then
  echo "Tests failed."
  exit 1
fi

echo "All checks passed."

#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

status=0

echo "==> Frontend lint"
npm run lint || status=1

echo "==> Frontend typecheck"
npm run typecheck || status=1

echo "==> Backend tests"
(
  cd backend
  python -m pytest -v
) || status=1

if [[ $status -ne 0 ]]; then
  echo "Tests failed."
  exit 1
fi

echo "All checks passed."

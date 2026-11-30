#!/bin/bash
# HomeAssist Phase 1 MySQL initialization.
# Runs only on first volume initialization (empty data directory).
# Uses Compose-provided MYSQL_* environment variables safely.

set -euo pipefail

validate_ident() {
  local name="$1"
  local value="$2"
  if [[ -z "${value}" ]]; then
    echo "ERROR: ${name} is empty" >&2
    exit 1
  fi
  if [[ ! "${value}" =~ ^[A-Za-z0-9_]+$ ]]; then
    echo "ERROR: ${name} contains unsupported characters: ${value}" >&2
    exit 1
  fi
}

validate_ident "MYSQL_DATABASE" "${MYSQL_DATABASE}"
validate_ident "MYSQL_USER" "${MYSQL_USER}"

echo "Initializing database '${MYSQL_DATABASE}' for user '${MYSQL_USER}'"

mysql --protocol=socket -uroot -p"${MYSQL_ROOT_PASSWORD}" <<EOSQL
SET NAMES utf8mb4;
SET CHARACTER SET utf8mb4;

ALTER DATABASE \`${MYSQL_DATABASE}\`
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_0900_ai_ci;

GRANT ALL PRIVILEGES ON \`${MYSQL_DATABASE}\`.* TO '${MYSQL_USER}'@'%';
FLUSH PRIVILEGES;
EOSQL

echo "MySQL initialization complete"

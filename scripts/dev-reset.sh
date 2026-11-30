#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

echo "WARNING: This will remove HomeAssist containers AND named volumes."
echo "Project source files will not be deleted."
read -r -p "Type RESET to continue: " confirmation

if [[ "$confirmation" != "RESET" ]]; then
  echo "Aborted."
  exit 1
fi

docker compose down -v
echo "Containers and volumes removed."

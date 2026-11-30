#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

if [[ ! -f .env ]]; then
  echo "Creating .env from .env.example"
  cp .env.example .env
fi

echo "Starting MySQL and Redis..."
docker compose up -d mysql redis

echo "Waiting for MySQL and Redis health..."
for i in {1..60}; do
  mysql_ok="$(docker inspect --format='{{.State.Health.Status}}' homeassist-mysql 2>/dev/null || echo starting)"
  redis_ok="$(docker inspect --format='{{.State.Health.Status}}' homeassist-redis 2>/dev/null || echo starting)"
  if [[ "$mysql_ok" == "healthy" && "$redis_ok" == "healthy" ]]; then
    break
  fi
  sleep 2
done

echo "Starting backend and Celery..."
docker compose up -d --build backend celery

cat <<'EOF'

Infrastructure is starting.

Frontend (run on host):
  npm install
  npm run dev:customer      # http://localhost:5173
  npm run dev:professional # http://localhost:5174
  npm run dev:admin        # http://localhost:5175
  npm run dev:all

API:
  http://localhost:8000/health
  http://localhost:8000/docs

EOF

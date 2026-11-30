#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

if [[ ! -f .env ]]; then
  echo "Creating .env from .env.example"
  cp .env.example .env
fi

echo "Starting Mode A stack (MySQL, Redis, backend, Celery)..."
docker compose up -d --build mysql redis backend celery

echo "Waiting for MySQL and Redis health..."
for _ in $(seq 1 60); do
  mysql_ok="$(docker inspect --format='{{.State.Health.Status}}' homeassist-mysql 2>/dev/null || echo starting)"
  redis_ok="$(docker inspect --format='{{.State.Health.Status}}' homeassist-redis 2>/dev/null || echo starting)"
  if [[ "$mysql_ok" == "healthy" && "$redis_ok" == "healthy" ]]; then
    break
  fi
  sleep 2
done

cat <<'EOF'

Mode A infrastructure is starting (backend inside Docker).

API (do NOT also start host Uvicorn on :8000):
  http://localhost:8000/health
  http://localhost:8000/docs

Host-published MySQL: 127.0.0.1:3307
Host-published Redis: 127.0.0.1:6379

Frontend (run on host):
  npm install
  npm run dev:all

Mode B (host backend) docs: docs/development-setup.md

EOF

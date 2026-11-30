#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

fail=0

check_http() {
  local name="$1"
  local url="$2"
  if curl -fsS --max-time 5 "$url" >/dev/null; then
    echo "OK   $name ($url)"
  else
    echo "FAIL $name ($url)"
    fail=1
  fi
}

check_tcp() {
  local name="$1"
  local host="$2"
  local port="$3"
  if (echo >"/dev/tcp/${host}/${port}") >/dev/null 2>&1; then
    echo "OK   $name (${host}:${port})"
  elif command -v nc >/dev/null 2>&1 && nc -z "$host" "$port" >/dev/null 2>&1; then
    echo "OK   $name (${host}:${port})"
  else
    # PowerShell-friendly fallback via docker when available
    if docker compose ps --status running 2>/dev/null | grep -qi "$name"; then
      echo "OK   $name (container running)"
    else
      echo "FAIL $name (${host}:${port})"
      fail=1
    fi
  fi
}

echo "HomeAssist health check"
check_tcp "mysql" "127.0.0.1" "${MYSQL_HOST_PORT:-3307}"
check_tcp "redis" "127.0.0.1" "${REDIS_HOST_PORT:-6379}"
check_http "fastapi" "http://127.0.0.1:8000/health"
check_http "customer" "http://127.0.0.1:5173"
check_http "professional" "http://127.0.0.1:5174"
check_http "admin" "http://127.0.0.1:5175"

if [[ $fail -ne 0 ]]; then
  exit 1
fi

echo "All checked endpoints responded."

# HomeAssist

Home services marketplace platform (Kolkata launch). **Phase 2** delivers authentication and user management on top of the Phase 1 foundation.

## Stack

- React + TypeScript + Vite + Tailwind (customer / professional / admin)
- FastAPI + SQLAlchemy + Alembic
- MySQL 8 + Redis + Celery
- OTP auth (HMAC), JWT access tokens, rotating HttpOnly refresh cookies
- Docker Compose

## Prerequisites

- Node.js `^20.19.0 || ^22.13.0 || >=24` (excludes Node 22.0–22.12 and Node 23.x)
- Python 3.12
- Docker Desktop

## Quick start (Mode A — backend in Docker)

```bash
cp .env.example .env
npm install
docker compose up -d --build
docker compose exec backend alembic upgrade head
npm run dev:all
```

API: http://localhost:8000  
Do **not** also run host Uvicorn on port 8000 while Mode A is active.

See [development-setup.md](docs/development-setup.md) for **Mode B** and super-admin bootstrap.

## Local URLs

| Service | URL |
|---|---|
| Customer web | http://localhost:5173 |
| Professional web | http://localhost:5174 |
| Admin web | http://localhost:5175 |
| API | http://localhost:8000 |
| Swagger | http://localhost:8000/docs |
| Health | http://localhost:8000/health |
| Ready | http://localhost:8000/api/v1/health/ready |
| MySQL (host) | `127.0.0.1:3307` |
| Redis (host) | `127.0.0.1:6379` |

## Common commands

```bash
# Frontends
npm run lint
npm run typecheck
npm run build
npm run dev:all

# Mode A stack
docker compose up -d --build
docker compose down

# Migrations (Mode A)
docker compose exec backend alembic upgrade head

# Bootstrap SUPER_ADMIN (Mode A example)
docker compose exec backend python -m app.cli.create_superadmin --phone +9198XXXXXXXX --name "Ops Lead"

# Full test workflow
bash scripts/test.sh
# PowerShell:
# powershell -ExecutionPolicy Bypass -File scripts\test.ps1
```

## Documentation

- [Architecture](docs/architecture.md)
- [Development setup](docs/development-setup.md)
- [API specification](docs/api-specification.md)
- [API conventions](docs/api-conventions.md)
- [Coding standards](docs/coding-standards.md)
- [Database design](docs/database-design.md)
- [Roadmap](docs/development-roadmap.md)
- [AGENTS.md](AGENTS.md) — instructions for Cursor/Codex agents

## Phase boundary

Phase 2 includes OTP login, sessions, roles, profile/addresses, and admin user management.

It does **not** include catalogue, bookings, payments, KYC, or analytics (Phase 3+).

# HomeAssist

HomeAssist is a home services marketplace for customers to discover and compare home services, with an initial launch focus on Kolkata, India. The platform is being built as a modular monolith: three separate web apps share one FastAPI backend and one MySQL database.

## Project status

**Phases 1–3 are complete. Phase 4 is next and has not started.** See the [development roadmap](docs/development-roadmap.md) for the full plan. Later phases remain planned work and are not part of the current implementation.

| Phase | Status | Scope |
|---|---|---|
| 1. Technical foundation | Complete | Monorepo, web apps, backend, database, Redis/Celery infrastructure, Docker Compose, documentation, and tests |
| 2. Authentication and user management | Complete | OTP sign-in, access and refresh tokens, roles, customer profiles and addresses, admin user APIs, and super-admin bootstrap |
| 3. Service catalogue and pricing | Complete | Categories, services, variants, add-ons, service areas, pricing estimates, public catalogue APIs, admin catalogue management, customer discovery, and seed data |
| 4. Professional onboarding | Next; not started | Professional profiles and verification/KYC foundations |
| 5–9 | Planned | Booking, allocation, payments and notifications, admin operations, and Kolkata pilot readiness |

## What the platform contains

- **Customer web app** for account access and browsing catalogue services and pricing.
- **Professional web app**, included in the monorepo; professional onboarding and operations are planned for a later phase.
- **Admin web app** for user and service catalogue administration.
- **Shared backend** providing versioned JSON APIs, authentication, user management, catalogue, and pricing functionality.
- **Local infrastructure** using MySQL 8, Redis, Celery, and Docker Compose.

The pricing engine supports fixed, starting-from, hourly, and inspection-based catalogue estimates. Catalogue estimates support discovery; booking and payment workflows are planned for later phases.

## Technology

- Frontend: React, TypeScript, Vite, Tailwind CSS, React Router, TanStack Query, Zustand, and Axios
- Backend: Python 3.12, FastAPI, SQLAlchemy, Alembic, and Pydantic
- Data and infrastructure: MySQL 8, Redis 7, Celery, Docker Compose, and Nginx configuration foundation

## Prerequisites

- Node.js `^20.19.0 || ^22.13.0 || >=24`
- Python 3.12
- Docker Desktop

## Quick start

The default setup (Mode A) runs MySQL, Redis, the backend, and Celery in Docker; the Vite apps run locally.

```bash
cp .env.example .env
npm install
docker compose up -d --build
docker compose exec backend alembic upgrade head
npm run dev:all
```

The API is available at http://localhost:8000. Do not also run host Uvicorn on port 8000 while Mode A is active. See [development setup](docs/development-setup.md) for configuration, Mode B, and super-admin bootstrap instructions.

## Local URLs

| Service | URL |
|---|---|
| Customer web | http://localhost:5173 |
| Professional web | http://localhost:5174 |
| Admin web | http://localhost:5175 |
| API | http://localhost:8000 |
| Swagger | http://localhost:8000/docs |
| Health | http://localhost:8000/health |
| Readiness | http://localhost:8000/api/v1/health/ready |
| MySQL (host) | `127.0.0.1:3307` |
| Redis (host) | `127.0.0.1:6379` |

## Common commands

```bash
# Frontend checks and builds
npm run lint
npm run typecheck
npm run build

# Start or stop the Mode A stack
docker compose up -d --build
docker compose down

# Apply database migrations
docker compose exec backend alembic upgrade head

# Run the full project workflow
bash scripts/test.sh
# PowerShell: powershell -ExecutionPolicy Bypass -File scripts\test.ps1
```

## Documentation

- [Development roadmap](docs/development-roadmap.md)
- [Architecture](docs/architecture.md)
- [Development setup](docs/development-setup.md)
- [API specification](docs/api-specification.md)
- [Database design](docs/database-design.md)
- [Phase 3 catalogue and pricing](docs/phase-3-service-catalogue.md)
- [Agent instructions](AGENTS.md)


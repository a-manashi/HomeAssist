# HomeAssist — Agent Instructions

Read this file before modifying any code in this repository.

## Project overview

HomeAssist is a production-oriented home services marketplace launching first in Kolkata, India.

This monorepo contains:

1. Customer web application (`apps/customer-web`)
2. Professional web application (`apps/professional-web`)
3. Admin web application (`apps/admin-web`)
4. Shared FastAPI backend (`backend`)
5. MySQL 8 database
6. Redis + Celery worker infrastructure
7. Docker Compose local infrastructure
8. Documentation under `docs/`

## Approved architecture

- Modular monolith (not microservices)
- Three independently runnable React + Vite apps
- One shared FastAPI application
- One MySQL database (`homeassist_db`)
- Redis for cache/broker infrastructure
- Celery for future asynchronous work
- Docker Compose for local infrastructure only
- No Kubernetes
- No unnecessary architectural complexity

## Technology stack

### Frontend

- React + TypeScript (strict)
- Vite
- Tailwind CSS
- shadcn/ui-compatible utilities (`cn`, design tokens)
- React Router
- TanStack Query
- Zustand
- Axios
- Lucide React

### Backend

- Python 3.12
- FastAPI + Uvicorn
- SQLAlchemy 2.x + PyMySQL
- Alembic
- Pydantic v2 + pydantic-settings
- Redis + Celery
- pytest, Ruff, mypy

### Infrastructure

- Docker / Docker Compose
- MySQL 8.0 (`utf8mb4`, InnoDB)
- Redis 7
- Nginx config foundation

## Directory conventions

- `apps/*` — frontend applications only
- `backend/app/core` — config, logging, exceptions, constants
- `backend/app/database` — SQLAlchemy base/session/health
- `backend/app/api/v1` — HTTP routers and schemas
- `backend/app/modules` — future business modules (empty in Phase 1)
- `backend/app/workers` — Celery application
- `backend/app/integrations` — external clients (Redis, later gateways)
- `backend/migrations` — Alembic migrations only
- `infrastructure` — Docker/MySQL/Nginx assets
- `docs` — architecture and process documentation
- `scripts` — developer convenience scripts

## Database conventions

- Engine: InnoDB
- Charset/collation: `utf8mb4` / `utf8mb4_0900_ai_ci`
- Store timestamps in UTC
- Display/local business timezone: `Asia/Kolkata`
- Monetary values: `DECIMAL` (never float)
- Prefer explicit primary keys and indexed foreign keys
- Schema changes only through Alembic
- Phase 1 must not create business tables (`users`, `bookings`, `services`, etc.)

## API conventions

- Prefix: `/api/v1`
- JSON request/response bodies
- Centralized exception handling
- Never leak connection strings, secrets, or stack traces to clients
- Health:
  - `GET /health`
  - `GET /api/v1/health`
  - `GET /api/v1/health/ready`
- Do not place SQL/query logic inside route handlers
- Use dependency injection and service/repository layers for business logic (future phases)

## Coding standards

- Type hints everywhere in Python
- TypeScript strict mode in all frontend apps
- Prefer clear names over abbreviations
- Keep modules small and cohesive
- No hardcoded secrets
- Do not log secrets or credentials
- Match existing style; avoid drive-by refactors
- Frontend placeholder pages only in Phase 1

## Security principles

- Secrets live in environment variables (`.env` is gitignored)
- `.env.example` is committed and must not contain production secrets
- CORS limited to known frontend origins
- JWT settings are reserved for Phase 2 — do not implement auth flows yet
- Validate configuration at startup

## Testing requirements

- Backend: pytest for health, config, DB/Redis connectivity, Celery init
- Frontend: lint, typecheck, production builds
- Docker: MySQL/Redis/backend/Celery start and connectivity
- Prefer real local integration for infrastructure smoke tests
- Mocks are acceptable for pure unit tests only

## Git workflow

- Small, focused commits
- Imperative commit subjects (e.g., `Add health readiness checks`)
- Do not commit `.env`, credentials, or generated secrets
- Do not push unless explicitly requested

## Phase boundaries (critical)

Implement only the currently approved phase.

**Phase 1 (current): technical foundation only**

Do **not** implement:

- Registration / OTP / login / JWT auth flows
- User or professional management / KYC
- Service catalogue / pricing
- Booking engine / allocation
- Payments / notifications
- Reviews / complaints
- Admin analytics

If a request asks for later-phase business functionality, stop and ask for explicit approval before implementing it.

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
- Redis for cache/broker infrastructure and OTP rate limits
- Celery for future asynchronous work
- Docker Compose for local infrastructure only
- No Kubernetes
- No shared frontend `packages/` workspace in Phase 2 (duplicate auth helpers per app)

## Technology stack

### Frontend

- React + TypeScript (strict)
- Vite
- Tailwind CSS
- React Router
- TanStack Query
- Zustand (access token kept in memory)
- Axios (`withCredentials` for refresh cookie)
- Lucide React

### Backend

- Python 3.12
- FastAPI + Uvicorn
- SQLAlchemy 2.x + PyMySQL
- Alembic
- Pydantic v2 + pydantic-settings
- PyJWT + phonenumbers
- Redis + Celery
- pytest, Ruff, mypy

### Infrastructure

- Docker / Docker Compose
- MySQL 8.0 (`utf8mb4`, InnoDB)
- Redis 7
- Nginx config foundation

## Directory conventions

- `apps/*` — frontend applications only
- `backend/app/core` — config, logging, exceptions, security, phone helpers
- `backend/app/database` — SQLAlchemy base/session/health
- `backend/app/api/v1` — HTTP router mount
- `backend/app/modules/auth|users|admin` — Phase 2 domain modules
- `backend/app/modules/catalog` — Phase 3 service catalogue and pricing
- `backend/app/cli` — trusted CLI tools (`create_superadmin`, `seed_catalog`)
- `backend/app/workers` — Celery application
- `backend/app/integrations` — Redis and future external clients
- `backend/migrations` — Alembic migrations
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
- Phase 2 tables: `users`, `roles`, `user_roles`, `user_addresses`, `otp_verifications`, `refresh_tokens`, `login_history`

## API conventions

- Prefix: `/api/v1`
- JSON request/response bodies
- Centralized exception handling
- Never leak connection strings, secrets, or stack traces to clients
- Health:
  - `GET /health`
  - `GET /api/v1/health`
  - `GET /api/v1/health/ready`
- Auth: `/api/v1/auth/*`
- Users: `/api/v1/users/me*`
- Admin: `/api/v1/admin/*` (ADMIN / SUPER_ADMIN)
- Do not place SQL/query logic inside route handlers
- Use dependency injection and service/repository layers

## Coding standards

- Type hints everywhere in Python
- TypeScript strict mode in all frontend apps
- Prefer clear names over abbreviations
- Keep modules small and cohesive
- No hardcoded secrets
- Do not log secrets, OTP codes, or credentials
- Match existing style; avoid drive-by refactors
- Keep Phase 1 teal/graphite visual language

## Runtime modes

- **Mode A (default):** MySQL + Redis + backend + Celery via Docker Compose. API at `localhost:8000`. Do not also run host Uvicorn on `:8000`.
- **Mode B:** Compose runs MySQL/Redis only; stop `backend`/`celery` containers; run Uvicorn/Celery on the host with `MYSQL_HOST=127.0.0.1`, `MYSQL_PORT=3307`, Redis on `127.0.0.1:6379`.
- SQLAlchemy and Alembic share `build_database_url()` / `Settings.database_url`.
- Node.js engine requirement: `^20.19.0 || ^22.13.0 || >=24`.

## Security principles

- Secrets live in environment variables (`.env` is gitignored)
- `.env.example` is committed with development placeholders only
- Application code must not embed insecure runtime password/JWT/OTP defaults
- Missing/blank required DB/Redis/Celery/JWT/OTP settings fail startup
- Production rejects known placeholder secrets and `OTP_PROVIDER=development`
- CORS limited to known frontend origins; cookie refresh/logout require Origin/Referer CSRF checks
- OTP stored as HMAC-SHA256 with `OTP_HASH_PEPPER`; refresh tokens as SHA-256 hashes only
- Access JWT ~15m via `Authorization: Bearer`; refresh via HttpOnly cookie with rotation + reuse detection
- SUPER_ADMIN bootstrap only via `python -m app.cli.create_superadmin`
- Never log passwords, OTP values, database URLs containing credentials, or JWT secrets

## Testing requirements

- Standard workflow: `scripts/test.sh` or `scripts/test.ps1`
- Must cover frontend lint, typecheck, production builds; backend ruff, mypy, pytest
- Integration tests must exercise MySQL, Redis, auth flows, and Celery worker round-trip
- Unexpected connectivity failures fail the suite (no silent skips)
- Optional skip only via explicit `HOMEASSIST_SKIP_INTEGRATION=1`
- Tests use the same Settings/URL builder as the application

## Git workflow

- Small, focused commits
- Imperative commit subjects
- Do not commit `.env`, credentials, or generated secrets
- Do not push unless explicitly requested

## Phase boundaries (critical)

Implement only the currently approved phase.

**Phase 3 (current): Service catalogue and pricing management**

In scope: categories/subcategories/services/variants/add-ons, pricing engine (FIXED / STARTING_FROM / HOURLY / INSPECTION_BASED), service areas, public catalogue APIs, admin catalogue CRUD, customer discovery UIs, development seed data.

Preserve Phase 2 authentication and user management.

Do **not** implement Phase 4+:

- Professional onboarding / KYC / skills / availability
- Booking engine / allocation / scheduling
- Payments / refunds / notifications beyond OTP
- Reviews / complaints / chat
- Coupons / loyalty / subscriptions / marketing campaigns
- Admin analytics dashboards

If a request asks for later-phase business functionality, stop and ask for explicit approval before implementing it.

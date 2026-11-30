# HomeAssist Architecture

## Summary

HomeAssist uses a **modular monolith**:

- Three independently runnable React frontends
- One shared FastAPI backend
- One MySQL 8 database
- Redis for caching and Celery broker/result backend
- Docker Compose for local infrastructure

This keeps operational complexity low while preserving clear module boundaries for future growth.

## Frontend applications

| App | Path | Dev URL | Purpose |
|---|---|---|---|
| Customer | `apps/customer-web` | http://localhost:5173 | OTP login, profile, addresses |
| Professional | `apps/professional-web` | http://localhost:5174 | OTP login for PROFESSIONAL role |
| Admin | `apps/admin-web` | http://localhost:5175 | Admin OTP login + user management |

Each app has its own Vite config, scripts, and deployment identity. Auth helpers are duplicated per app in Phase 2 (no shared `packages/` workspace).

## Backend

`backend/app` is organized as:

- `core` — settings, logging, exceptions, security, phone helpers
- `database` — SQLAlchemy engine/session/health
- `api/v1` — HTTP router mount (health + modules)
- `modules/auth` — OTP, JWT/refresh sessions, auth routes
- `modules/users` — profile and addresses
- `modules/admin` — admin user APIs
- `cli` — trusted bootstrap tools (`create_superadmin`)
- `workers` — Celery app
- `integrations` — Redis and future external systems

Domain logic lives under `backend/app/modules` without splitting into microservices.

## Data and async infrastructure

- **MySQL** stores durable application state.
- **Redis** supports cache, Celery messaging, and OTP rate limits.
- **Celery** provides async execution capacity; smoke task only until later phases.
- **Auth sessions:** short-lived JWT access tokens (`tv` claim) + single-use rotating opaque refresh cookies; conflict/reuse policy in `docs/refresh-concurrency.md`.

## Docker architecture

Compose services:

1. `mysql`
2. `redis`
3. `backend` (`172.28.0.20`)
4. `celery`
5. `nginx` (`172.28.0.10`, published `${NGINX_PORT:-8080}`) — authoritative reverse proxy; see `docs/trusted-proxy.md`

Frontends run on the host with npm for fast local iteration. Internal service DNS uses container names (`mysql`, `redis`).

### Backend modes

- **Mode A (recommended):** API runs in the `backend` container on port 8000. Host browsers/tools use `http://localhost:8000` (local) or nginx on `:8080`. Do not also start host Uvicorn on the same port. Production should expose nginx only.
- **Mode B:** Only `mysql` and `redis` run in Compose. Stop `backend`/`celery` containers, then run Uvicorn/Celery on the host using published ports (`127.0.0.1:3307` for MySQL, `127.0.0.1:6379` for Redis) with `--no-proxy-headers`.

MySQL initialization (`infrastructure/docker/mysql/init/001-init.sh`) runs once on first volume create and applies charset/grants for the configured `MYSQL_DATABASE` / `MYSQL_USER`.

### Configuration

`app.core.config.build_database_url()` is the single MySQL URL builder used by SQLAlchemy and Alembic.

## Future extensibility

Later phases can add modules, migrations, and background tasks without changing the overall topology. If a true service split becomes necessary, module boundaries already exist — but that split is not part of the current plan.

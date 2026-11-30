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
| Customer | `apps/customer-web` | http://localhost:5173 | Household booking experience (future) |
| Professional | `apps/professional-web` | http://localhost:5174 | Worker portal (future) |
| Admin | `apps/admin-web` | http://localhost:5175 | Operations console (future) |

Each app has its own Vite config, scripts, and deployment identity. They share design tokens and conventions, not a heavy shared build system.

## Backend

`backend/app` is organized as:

- `core` — settings, logging, exceptions
- `database` — SQLAlchemy engine/session/health
- `api/v1` — HTTP surface
- `modules` — future domain modules
- `workers` — Celery app
- `integrations` — Redis and future external systems

Business logic will be added as modules under `backend/app/modules` without splitting into microservices.

## Data and async infrastructure

- **MySQL** stores durable application state.
- **Redis** supports cache and Celery messaging.
- **Celery** provides async execution capacity; Phase 1 only includes a smoke task.

## Docker architecture

Compose services:

1. `mysql`
2. `redis`
3. `backend`
4. `celery`

Frontends run on the host with npm for fast local iteration. Internal service DNS uses container names (`mysql`, `redis`).

## Future extensibility

Later phases can add modules, migrations, and background tasks without changing the overall topology. If a true service split becomes necessary, module boundaries already exist — but that split is not part of the current plan.

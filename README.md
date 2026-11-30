# HomeAssist

Home services marketplace platform (Kolkata launch). Phase 1 establishes the technical foundation only.

## Stack

- React + TypeScript + Vite + Tailwind (customer / professional / admin)
- FastAPI + SQLAlchemy + Alembic
- MySQL 8 + Redis + Celery
- Docker Compose

## Quick start

```bash
cp .env.example .env
npm install
cd backend && python -m venv .venv && source .venv/Scripts/activate && pip install -r requirements.txt && cd ..
bash scripts/dev-start.sh
npm run dev:all
```

## Local URLs

| Service | URL |
|---|---|
| Customer web | http://localhost:5173 |
| Professional web | http://localhost:5174 |
| Admin web | http://localhost:5175 |
| API | http://localhost:8000 |
| Swagger | http://localhost:8000/docs |
| Health | http://localhost:8000/health |

## Common commands

```bash
npm run dev:customer
npm run lint
npm run typecheck
npm run build

cd backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
pytest -v
ruff check .
mypy app
alembic upgrade head

docker compose up -d --build
docker compose down
```

## Documentation

- [Architecture](docs/architecture.md)
- [Development setup](docs/development-setup.md)
- [API conventions](docs/api-conventions.md)
- [Coding standards](docs/coding-standards.md)
- [Database design](docs/database-design.md)
- [Roadmap](docs/development-roadmap.md)
- [AGENTS.md](AGENTS.md) — instructions for Cursor/Codex agents

## Phase boundary

Phase 1 does **not** include authentication, bookings, payments, or other business modules.

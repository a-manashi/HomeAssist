# Coding Standards

## Python

- Python 3.12
- Type hints on public functions
- Ruff for lint/format, mypy for types
- FastAPI dependencies for request-scoped resources
- No SQL in route handlers
- UTC for persisted timestamps

## TypeScript / React

- Strict TypeScript
- Function components
- Keep pages thin; isolate API/state helpers
- Use TanStack Query for server state, Zustand for lightweight client state
- Accessible controls and semantic HTML

## SQLAlchemy

- SQLAlchemy 2.x style
- Explicit sessions via `get_db`
- Health checks live in `database/health.py`
- Models belong with future modules, not in routers

## Naming

- Python: `snake_case`
- TypeScript: `camelCase` values, `PascalCase` components/types
- Files: match export intent (`HomePage.tsx`, `celery_app.py`)

## Error handling

- Raise typed application errors (`AppError` hierarchy)
- Central handlers convert errors to JSON
- Log unexpected exceptions without secrets

## Logging

- Structured, level-based logs
- Never log passwords, tokens, or full connection strings

## Testing

- pytest for backend
- ESLint + `tsc` + Vite build for frontend
- Prefer real Docker dependencies for infrastructure smoke verification

## Git commits

- Imperative mood
- Focus on why
- Do not commit `.env` or secrets

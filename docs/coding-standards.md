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

## Secrets and configuration

- Load secrets from environment / `.env` only
- Do not hardcode runtime DB passwords or JWT secrets in application code
- Reject blank required settings; reject placeholder secrets when `APP_ENV=production`
- Reject `OTP_PROVIDER=development` when `APP_ENV=production`
- Never log credentials, OTP codes, or URLs that embed passwords

## Auth (Phase 2)

- Phone numbers normalized to E.164 (`phonenumbers`, default region `IN`)
- OTP hashed with HMAC-SHA256 + `OTP_HASH_PEPPER`
- Access JWT in memory on frontends; refresh token only as HttpOnly cookie
- Cookie refresh/logout require CSRF Origin/Referer checks against `CORS_ORIGINS`
- Do not introduce a shared FE package for auth helpers in Phase 2

## Testing

- Use `scripts/test.sh` / `scripts/test.ps1` for the standard workflow
- pytest for backend unit + integration checks
- ESLint + `tsc` + Vite build for frontend
- MySQL/Redis/Celery integration failures must fail (unless `HOMEASSIST_SKIP_INTEGRATION=1`)
- Prefer real Docker dependencies for infrastructure smoke verification

## Git commits

- Imperative mood
- Focus on why
- Do not commit `.env` or secrets

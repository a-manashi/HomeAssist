# Development Setup

## Prerequisites

- Windows 10/11 with Docker Desktop
- Git + Git Bash (recommended for shell scripts)
- Node.js 20+
- Python 3.12+
- Make is optional (`Makefile` provided)

WSL is not required for normal development.

## 1. Clone and environment

```bash
cd /d/MyProfileProjects/HomeAssist
cp .env.example .env
```

PowerShell:

```powershell
Copy-Item .env.example .env
```

Edit `.env` if needed. Defaults are suitable for local Docker Compose.

## 2. Install frontend dependencies

```bash
npm install
```

## 3. Install backend dependencies

```bash
cd backend
python -m venv .venv
# Git Bash
source .venv/Scripts/activate
# PowerShell
# .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
cd ..
```

## 4. Start infrastructure

```bash
bash scripts/dev-start.sh
```

Or:

```bash
docker compose up -d --build
```

This starts MySQL, Redis, backend, and Celery.

For host-side API development, set in `.env`:

```env
MYSQL_HOST=localhost
REDIS_HOST=localhost
CELERY_BROKER_URL=redis://localhost:6379/1
CELERY_RESULT_BACKEND=redis://localhost:6379/2
```

Then:

```bash
cd backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## 5. Start frontends

```bash
npm run dev:customer
npm run dev:professional
npm run dev:admin
# or
npm run dev:all
```

## 6. Useful URLs

- Customer: http://localhost:5173
- Professional: http://localhost:5174
- Admin: http://localhost:5175
- API health: http://localhost:8000/health
- Swagger: http://localhost:8000/docs

## 7. Database migrations

```bash
cd backend
alembic current
alembic upgrade head
alembic revision -m "description"
```

## 8. Tests

```bash
bash scripts/test.sh
# or
npm run lint && npm run typecheck
cd backend && pytest -v
```

## 9. Stop / reset

```bash
bash scripts/dev-stop.sh      # keep volumes
bash scripts/dev-reset.sh     # requires typing RESET
```

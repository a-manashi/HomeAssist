# Development Setup

## Prerequisites

- Windows 10/11 with Docker Desktop
- Git + Git Bash (recommended for shell scripts) and/or PowerShell
- **Node.js `^20.19.0 || ^22.13.0 || >=24`** (excludes Node 22.0–22.12 and Node 23.x; matches locked `eslint-visitor-keys`)
- Python 3.12 (recommended: `py -3.12` on Windows)
- Make is optional (`Makefile` provided)

WSL is not required for normal development.

## 1. Clone and environment

Git Bash:

```bash
cd /d/MyProfileProjects/HomeAssist
cp .env.example .env
```

PowerShell:

```powershell
Set-Location D:\MyProfileProjects\HomeAssist
Copy-Item .env.example .env
```

`.env.example` contains **development placeholders only**. Runtime code does not embed insecure password defaults. Replace secrets before shared/staging/production use.

## 2. Install frontend dependencies

```bash
node -v   # must satisfy ^20.19.0 || ^22.13.0 || >=24
npm install
```

## 3. Install backend dependencies (host tooling / Mode B)

```bash
cd backend
py -3.12 -m venv .venv
```

Git Bash:

```bash
source .venv/Scripts/activate
pip install -r requirements.txt
cd ..
```

PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Set-Location ..
```

## 4. Backend execution modes

Choose **one** backend mode. Do not run both on port 8000.

### Mode A — Backend inside Docker (recommended default)

Starts MySQL, Redis, FastAPI, and Celery in Compose.

Git Bash:

```bash
docker compose up -d --build
# or
bash scripts/dev-start.sh
```

PowerShell:

```powershell
docker compose up -d --build
```

Access API at `http://localhost:8000`.

- Inside Compose network: `MYSQL_HOST=mysql`, `MYSQL_PORT=3306`
- Host-published MySQL port: `127.0.0.1:3307` (`MYSQL_HOST_PORT`)
- Host-published Redis port: `127.0.0.1:6379` (`REDIS_HOST_PORT`)

**Do not** start a second Uvicorn process on the host while Mode A backend is running.

### Mode B — Backend on the host

Use this when you want local Uvicorn reload outside containers.

1. Start only MySQL and Redis:

```bash
docker compose up -d mysql redis
```

2. Stop containerized API/worker to avoid port `8000` conflicts:

```bash
docker compose stop backend celery
```

3. Point host processes at published ports (Mode B). Either edit `.env` temporarily or export overrides:

Git Bash:

```bash
export MYSQL_HOST=127.0.0.1
export MYSQL_PORT=3307
export REDIS_HOST=127.0.0.1
export REDIS_PORT=6379
export CELERY_BROKER_URL=redis://127.0.0.1:6379/1
export CELERY_RESULT_BACKEND=redis://127.0.0.1:6379/2
```

PowerShell:

```powershell
$env:MYSQL_HOST='127.0.0.1'
$env:MYSQL_PORT='3307'
$env:REDIS_HOST='127.0.0.1'
$env:REDIS_PORT='6379'
$env:CELERY_BROKER_URL='redis://127.0.0.1:6379/1'
$env:CELERY_RESULT_BACKEND='redis://127.0.0.1:6379/2'
```

4. Start API and (optional) Celery on the host:

```bash
cd backend
source .venv/Scripts/activate   # PowerShell: .\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
celery -A app.workers.celery_app.celery_app worker --loglevel=INFO
```

## 5. Start frontends (always on host)

```bash
npm run dev:customer      # http://localhost:5173
npm run dev:professional  # http://localhost:5174
npm run dev:admin         # http://localhost:5175
npm run dev:all
```

## 6. Useful URLs

- Customer: http://localhost:5173
- Professional: http://localhost:5174
- Admin: http://localhost:5175
- API health: http://localhost:8000/health
- API ready: http://localhost:8000/api/v1/health/ready
- Swagger: http://localhost:8000/docs

## 7. Database migrations (Alembic)

SQLAlchemy and Alembic both use `app.core.config.build_database_url()` / `Settings.database_url`.

Phase 2 migrations: `0001_auth_user_management`, `0002_auth_purpose_and_hardening`, `0003_user_token_version` (users, roles, OTP, refresh tokens, addresses, login history, token_version).

### Mode A (inside backend container)

```bash
docker compose exec backend alembic current
docker compose exec backend alembic upgrade head
docker compose exec backend alembic revision -m "description"
```

### Mode B (host)

With Mode B MySQL settings exported (`127.0.0.1:3307`):

```bash
cd backend
source .venv/Scripts/activate
alembic current
alembic upgrade head
alembic revision -m "description"
```

## 7b. Bootstrap SUPER_ADMIN

Admin / super-admin accounts are **not** created via public APIs.

**Create** (PENDING, phone unverified — no bypass):

```bash
# Mode A
docker compose exec backend python -m app.cli.create_superadmin --phone +9198XXXXXXXX --name "Ops Lead"

# Mode B
cd backend
python -m app.cli.create_superadmin --phone +9198XXXXXXXX --name "Ops Lead"
```

Then complete normal `admin_login` OTP verification on the admin app (`http://localhost:5175`) to verify the phone and activate the account.

**Promote** an existing verified ACTIVE account (explicit confirmation):

```bash
python -m app.cli.create_superadmin --phone +9198XXXXXXXX --promote --yes --operator "alice"
```

Promotion bumps `token_version`, revokes refresh sessions, and writes an audit row. Suspended/blocked accounts are not silently reactivated.

### Security test focus commands

```bash
cd backend
pytest tests/test_refresh_concurrency.py tests/test_otp_concurrency.py \
  tests/test_address_isolation.py tests/test_client_ip.py \
  tests/test_superadmin_cli.py tests/test_auth.py -q
```

## 8. MySQL initialization behavior

- Init scripts under `infrastructure/docker/mysql/init/` run **only** when the MySQL data volume is first created.
- `001-init.sh` reads `MYSQL_DATABASE` and `MYSQL_USER` from the container environment, validates them as SQL identifiers, then applies charset/collation and grants.
- Changing database/user names later requires a new empty volume (destructive). Do not remove existing volumes without explicit approval.

## 9. Tests

Standard Phase 1 workflow (frontend lint/typecheck/build + backend ruff/mypy/pytest including MySQL, Redis, and Celery worker round-trip):

Git Bash:

```bash
bash scripts/test.sh
```

PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\test.ps1
```

Notes:

- The standard scripts force Mode B connection targets (`127.0.0.1:3307` / Redis `6379`) so host pytest can reach Compose-published services.
- Credentials still come from `.env` (not hardcoded in tests).
- Unexpected MySQL/Redis/Celery failures **fail** the suite.
- Optional skip only: `HOMEASSIST_SKIP_INTEGRATION=1` (unit checks still run; integration tests are skipped).
- `scripts/test.ps1` Python discovery order: `backend\.venv\Scripts\python.exe` → `py -3.12` → compatible system `python`. It fails clearly if no Python 3.12 interpreter is available.

## 10. Stop / reset

```bash
bash scripts/dev-stop.sh      # keep volumes
bash scripts/dev-reset.sh     # requires typing RESET (destructive)
```

PowerShell equivalent stop:

```powershell
docker compose down
```

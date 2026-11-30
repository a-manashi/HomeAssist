.PHONY: help install env up up-infra down reset logs backend-test frontend-lint frontend-typecheck frontend-build test health migrate migrate-status migrate-docker celery

help:
	@echo "HomeAssist development commands"
	@echo ""
	@echo "  make env                 Copy .env.example to .env if missing"
	@echo "  make install             Install npm workspace dependencies"
	@echo "  make up                  Mode A: MySQL + Redis + backend + Celery"
	@echo "  make up-infra            Mode B deps: MySQL + Redis only"
	@echo "  make down                Stop containers (preserve volumes)"
	@echo "  make reset               Print destructive reset guidance"
	@echo "  make logs                Tail Docker Compose logs"
	@echo "  make health              Run health-check script"
	@echo "  make test                Full Phase 1 verification workflow"
	@echo "  make frontend-lint       Lint all frontend apps"
	@echo "  make frontend-typecheck  TypeScript check all frontend apps"
	@echo "  make frontend-build      Production build all frontend apps"
	@echo "  make backend-test        Run pytest"
	@echo "  make migrate-docker      alembic upgrade head (Mode A container)"
	@echo "  make migrate             alembic upgrade head (Mode B host)"
	@echo "  make migrate-status      alembic current (Mode B host)"
	@echo "  make celery              Start Celery worker (Mode B host)"
	@echo ""
	@echo "Mode A API: docker compose up -d --build"
	@echo "Mode B API: stop backend/celery containers, then host uvicorn on :8000"
	@echo "Frontends:  npm run dev:customer | dev:professional | dev:admin | dev:all"

env:
	@if not exist .env copy .env.example .env

install:
	npm install

up:
	docker compose up -d --build

up-infra:
	docker compose up -d mysql redis

down:
	docker compose down

reset:
	@echo "WARNING: This removes containers AND volumes."
	@echo "Run: docker compose down -v"

logs:
	docker compose logs -f

health:
	bash scripts/health-check.sh

test:
	bash scripts/test.sh

frontend-lint:
	npm run lint

frontend-typecheck:
	npm run typecheck

frontend-build:
	npm run build

backend-test:
	cd backend && python -m pytest -v

migrate-docker:
	docker compose exec backend alembic upgrade head

migrate:
	cd backend && alembic upgrade head

migrate-status:
	cd backend && alembic current

celery:
	cd backend && celery -A app.workers.celery_app.celery_app worker --loglevel=info

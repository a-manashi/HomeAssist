.PHONY: help install env up down reset logs backend-test frontend-lint frontend-typecheck frontend-build test health migrate migrate-status celery

help:
	@echo "HomeAssist development commands"
	@echo ""
	@echo "  make env                 Copy .env.example to .env if missing"
	@echo "  make install             Install npm workspace dependencies"
	@echo "  make up                  Start MySQL, Redis, backend, Celery"
	@echo "  make down                Stop containers (preserve volumes)"
	@echo "  make reset               Remove containers and volumes (destructive)"
	@echo "  make logs                Tail Docker Compose logs"
	@echo "  make health              Run health-check script"
	@echo "  make test                Run frontend checks + backend tests"
	@echo "  make frontend-lint       Lint all frontend apps"
	@echo "  make frontend-typecheck  TypeScript check all frontend apps"
	@echo "  make frontend-build      Production build all frontend apps"
	@echo "  make backend-test        Run pytest"
	@echo "  make migrate             alembic upgrade head"
	@echo "  make migrate-status      alembic current"
	@echo "  make celery              Start Celery worker (host-side)"
	@echo ""
	@echo "Frontend (host):  npm run dev:customer | dev:professional | dev:admin | dev:all"
	@echo "Backend (host):   cd backend && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000"

env:
	@if not exist .env copy .env.example .env

install:
	npm install

up:
	docker compose up -d --build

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

migrate:
	cd backend && alembic upgrade head

migrate-status:
	cd backend && alembic current

celery:
	cd backend && celery -A app.workers.celery_app.celery_app worker --loglevel=info

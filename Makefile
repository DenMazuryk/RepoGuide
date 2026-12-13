# RepoGuide developer commands. Needs: Docker, uv, pnpm (see AGENTS.md).

BACKEND  := backend
FRONTEND := frontend
UV       := cd $(BACKEND) && uv run

.PHONY: help install db-up db-down migrate dev test test-backend test-frontend \
        lint arch-test typecheck format

help:
	@grep -E '^[a-z-]+:.*?## ' $(MAKEFILE_LIST) | awk -F':.*?## ' '{printf "  %-14s %s\n", $$1, $$2}'

install: ## Install backend and frontend dependencies (local only)
	cd $(BACKEND) && uv sync
	cd $(FRONTEND) && pnpm install --frozen-lockfile

db-up: ## Start local Postgres + pgvector and wait until healthy
	docker compose up -d --wait db

db-down: ## Stop local Postgres (data volume is kept)
	docker compose down

migrate: db-up ## Apply all migrations
	$(UV) alembic upgrade head

dev: install migrate ## Run backend (:8000) and frontend (:3000); Ctrl+C stops both
	@trap 'kill 0' INT TERM EXIT; \
	(cd $(BACKEND) && uv run uvicorn app.main:app --reload --port 8000) & \
	(cd $(FRONTEND) && pnpm dev --port 3000) & \
	wait

test: test-backend test-frontend ## Run all tests

test-backend: install migrate
	$(UV) pytest

test-frontend: install
	cd $(FRONTEND) && pnpm test

lint: install ## Ruff, import contracts between contexts, ESLint
	$(UV) ruff check . ../migrations
	$(UV) ruff format --check . ../migrations
	$(UV) lint-imports
	cd $(FRONTEND) && pnpm lint

arch-test: install ## Import contracts only (context independence, layer order)
	$(UV) lint-imports

typecheck: install ## mypy + tsc
	$(UV) mypy
	cd $(FRONTEND) && pnpm typecheck

format: install ## Auto-format backend code
	$(UV) ruff format . ../migrations
	$(UV) ruff check --fix . ../migrations

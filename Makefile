# AgentCloud developer/operator shortcuts. Run `make help`.
SHELL := /bin/bash
COMPOSE ?= docker compose
PROD := $(COMPOSE) -f docker-compose.prod.yml
SANDBOX_IMAGE ?= agentcloud-analyzer-sandbox:latest

.PHONY: help env sandbox-image up down logs ps test test-all lint migrate prod-up prod-down prod-logs backup-db

help:
	@grep -E '^[a-z-]+:.*?## ' $(MAKEFILE_LIST) | awk -F':.*?## ' '{printf "  %-14s %s\n", $$1, $$2}'

env: ## Create .env from .env.example with generated tokens/keys (never overwrites)
	@bash scripts/init-env.sh

sandbox-image: ## Build the analyzer sandbox image used by every workspace
	docker build -f Dockerfile.sandbox -t $(SANDBOX_IMAGE) .

up: env sandbox-image ## Build and start the dev stack
	DOCKER_GID=$$(stat -c %g /var/run/docker.sock 2>/dev/null || echo 999) $(COMPOSE) up --build -d
	@echo "Frontend http://localhost:8501  Backend http://localhost:8000  Apps http://<slug>.localhost:8080"

down: ## Stop the dev stack (deployed app containers keep running)
	$(COMPOSE) down

logs: ## Follow dev logs
	$(COMPOSE) logs -f --tail=100

ps:
	$(COMPOSE) ps

test: ## Unit tests for every suite
	bash scripts/run_all_tests.sh --unit

test-all: ## Unit + Docker integration tests
	bash scripts/run_all_tests.sh

lint:
	ruff check apps services

migrate: ## Apply database migrations in the running backend container
	$(COMPOSE) exec backend alembic upgrade head

prod-up: sandbox-image ## Build and start the production stack
	DOCKER_GID=$$(stat -c %g /var/run/docker.sock) $(PROD) up -d --build

prod-down:
	$(PROD) down

prod-logs:
	$(PROD) logs -f --tail=100

backup-db: ## Dump Postgres to ./backups/
	@mkdir -p backups
	$(PROD) exec -T postgres sh -c 'pg_dump -U "$$POSTGRES_USER" -Fc "$$POSTGRES_DB"' > backups/agentcloud-$$(date +%Y%m%d-%H%M%S).dump

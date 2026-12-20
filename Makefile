# Variablen
COMPOSE := docker compose
EXEC    := $(COMPOSE) exec web
MANAGE  := $(EXEC) python manage.py

# Farben
GREEN  := \033[0;32m
YELLOW := \033[0;33m
CYAN   := \033[0;36m
RED    := \033[0;31m
RESET  := \033[0m

.PHONY: help up down build restart logs shell migrate seed clean quickstart wait-db test

help: ## Zeigt diese Hilfe an
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | \
	  awk 'BEGIN {FS = ":.*?## "}; {printf "$(CYAN)%-20s$(RESET) %s\n", $$1, $$2}'

## --- Hauptbefehl ---

quickstart: build up migrations migrate seed ## Volles Setup: Start, Migration, Seed & Index
	@echo "$(GREEN)╔═══════════════════════════════════════════════════════════╗$(RESET)"
	@echo "$(GREEN)║  BürgerPortal bereit: http://localhost:8000               ║$(RESET)"
	@echo "$(GREEN)║  Admin:      admin / admin1234                            ║$(RESET)"
	@echo "$(GREEN)╚═══════════════════════════════════════════════════════════╝$(RESET)"

## --- Docker Management ---

build: ## Rebuild ohne Cache
	$(COMPOSE) build --no-cache

up:
	$(COMPOSE) up -d
	@echo "Warte auf Datenbank..."
	@until $(MANAGE) migrate --check >/dev/null 2>&1; do \
		printf "."; \
		sleep 2; \
	done
	@echo "\n$(GREEN)✓ Datenbank bereit.$(RESET)"
	@$(MANAGE) demo_data 2>/dev/null || true

wait-db: ## Wartet, bis die Datenbank wirklich bereit ist
	@echo "$(YELLOW)Warte auf Datenbank-Verbindung...$(RESET)"
	@until $(COMPOSE) exec db pg_isready -U postgres > /dev/null 2>&1; do \
		printf "."; sleep 1; \
	done
	@echo "$(GREEN) DB ist bereit!$(RESET)"

down: ## Stoppt Container
	$(COMPOSE) down

clean: ## Stoppt Container und löscht Volumes (Achtung: Datenverlust!)
	$(COMPOSE) down -v --remove-orphans

## --- Django Management ---

migrate: ## Führt Datenbank-Migrationen aus
	$(MANAGE) migrate

migrations: ## Erstellt neue Migrationen
	$(MANAGE) makemigrations

seed: ## Nur Demo-Daten einspielen
	$(MANAGE) demo_data

shell: ## Django Shell
	$(MANAGE) shell

bash: ## Bash im Web-Container
	$(EXEC) bash

logs: ## Live-Logs
	$(COMPOSE) logs -f web

test: ## Führt Django- und Frontendtests aus
	$(MANAGE) test
	$(COMPOSE) exec vite npm test
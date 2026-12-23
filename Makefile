COMPOSE := docker compose
RUN     := $(COMPOSE) run --rm --no-deps web
MANAGE  := $(COMPOSE) exec web python manage.py

.DEFAULT_GOAL := help
.PHONY: help up down logs shell migrations migrate seed reset-demo test lint typecheck format check frontend lock prod-up prod-down clean

help: ## Zeigt diese Übersicht
	@awk 'BEGIN {FS = ":.*?## "} /^[a-z-]+:.*?## / {printf "  \033[36m%-12s\033[0m %s\n", $$1, $$2}' $(MAKEFILE_LIST)

up: ## Startet die Entwicklungsumgebung
	$(COMPOSE) up --build --wait

down: ## Stoppt die Entwicklungsumgebung, Daten bleiben erhalten
	$(COMPOSE) down

logs: ## Zeigt laufende Protokolle
	$(COMPOSE) logs -f web vite

shell: ## Öffnet die Django-Shell
	$(MANAGE) shell

migrations: ## Erstellt neue Migrationen
	$(MANAGE) makemigrations

migrate: ## Wendet Migrationen an
	$(MANAGE) migrate

seed: ## Legt Demo-Daten an, falls noch keine Anliegen existieren
	$(MANAGE) demo_data

reset-demo: ## Löscht ALLE Anliegen und Konten und legt Demo-Daten neu an
	$(MANAGE) demo_data --clear

test: ## Backend-Tests mit Abdeckung
	$(COMPOSE) up -d --wait db
	$(RUN) pytest -n auto --cov

lint: ## Prüft Stil und typische Fehler (Python)
	$(RUN) sh -c "ruff format --check . && ruff check ."

typecheck: ## Prüft Typen (Python)
	$(RUN) mypy .

format: ## Formatiert den gesamten Code
	$(RUN) sh -c "ruff format . && ruff check --fix ."
	npm run format

frontend: ## Alle Frontend-Prüfungen einschließlich Build
	npm run check

check: lint typecheck test frontend ## Alles, was auch die CI prüft

lock: ## Aktualisiert alle Abhängigkeiten auf die neuesten erlaubten Versionen
	$(RUN) uv lock --upgrade
	npm update

prod-up: ## Startet den produktionsnahen Stack
	$(COMPOSE) -f compose.prod.yaml up --build --wait

prod-down: ## Stoppt den produktionsnahen Stack
	$(COMPOSE) -f compose.prod.yaml down

clean: ## Entfernt Container UND Datenbank der Entwicklungsumgebung
	$(COMPOSE) down --volumes --remove-orphans

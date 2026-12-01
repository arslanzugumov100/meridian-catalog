SHELL := /bin/bash
UV ?= uv
PLATFORM ?= ../meridian-platform
PORT ?= 8011
MODULE ?= meridian_catalog.main:app

.PHONY: help sync lock test lint fmt typecheck run build clean

help: ## Show targets
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "} {printf "  %-12s %s\n", $$1, $$2}'

sync: ## Install dependencies
	$(UV) sync --dev

lock: ## Refresh uv.lock
	$(UV) lock

test: ## Unit tests, 8 workers
	$(UV) run pytest -n 8 --dist loadscope

lint: ## Lint and format check
	$(UV) run ruff check .
	$(UV) run ruff format --check .

fmt: ## Auto-format
	$(UV) run ruff format .
	$(UV) run ruff check --fix .

typecheck: ## Strict type check
	$(UV) run mypy src tests

run: ## Run the service locally
	$(UV) run uvicorn $(MODULE) --reload --port $(PORT)

build: ## Build the Docker image with the platform sibling context
	docker build --build-context platform=$(PLATFORM) -t meridian/catalog:0.1.0 .

clean: ## Remove caches and build artifacts
	rm -rf build dist .pytest_cache .mypy_cache .ruff_cache .hypothesis htmlcov coverage.xml
	find . -type d -name __pycache__ -prune -exec rm -rf {} +

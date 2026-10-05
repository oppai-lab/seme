UV := uv
# --locked: fail instead of silently rewriting uv.lock when pyproject.toml has changed.
RUN := $(UV) run --locked

.DEFAULT_GOAL := help

.PHONY: help setup install-hooks sync lock lock-check upgrade audit build format format-check lint typecheck test test-fast test-cov check clean

help: ## Show available commands
	@awk 'BEGIN {FS = ":.*## "; printf "Usage: make <target>\n\nTargets:\n"} /^[a-zA-Z_-]+:.*## / {printf "  %-14s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

setup: uv.lock sync install-hooks ## Create the environment and install Git hooks

# Only runs when the lockfile does not exist yet, i.e. right after generation.
uv.lock:
	$(UV) lock

install-hooks: ## Install the pre-commit and pre-push hooks
	$(RUN) prek install

sync: ## Synchronize .venv from uv.lock
	$(UV) sync --locked --all-groups

lock: ## Refresh uv.lock after editing pyproject.toml by hand
	$(UV) lock

lock-check: ## Verify uv.lock is in sync with pyproject.toml
	$(UV) lock --check

upgrade: ## Upgrade every locked dependency
	$(UV) lock --upgrade
	$(UV) sync --locked --all-groups

audit: ## Report known vulnerabilities in the dependencies
	$(UV) audit --preview-features audit-command

build: ## Build the wheel and source distribution
	$(UV) build

format: ## Apply Ruff fixes and formatting
	$(RUN) ruff check --fix .
	$(RUN) ruff format .

format-check: ## Check formatting without changing files
	$(RUN) ruff format --check .

lint: ## Run Ruff linting
	$(RUN) ruff check .

typecheck: ## Run ty static type checking
	$(RUN) ty check

test: ## Run tests
	$(RUN) pytest

test-fast: ## Run tests, skipping the ones marked slow
	$(RUN) pytest -m "not slow"

test-cov: ## Run tests and enforce the coverage gate
	$(RUN) pytest --cov --cov-report=term-missing

check: lock-check format-check lint typecheck test-cov ## The full quality gate, also run on git push

clean: ## Remove generated caches and build artifacts
	rm -rf .coverage coverage.xml htmlcov .pytest_cache .ruff_cache .ty_cache build dist
	find src tests -type d -name __pycache__ -prune -exec rm -rf {} +

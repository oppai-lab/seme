UV := uv
RUN := $(UV) run --locked

.DEFAULT_GOAL := help

.PHONY: help sync lock format lint typecheck test test-fast check

help: ## Show available commands
	@awk 'BEGIN {FS = ":.*## "; printf "Usage: make <target>\n\nTargets:\n"} /^[a-zA-Z_-]+:.*## / {printf "  %-10s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

sync: ## Synchronize .venv from uv.lock
	$(UV) sync --locked

lock: ## Refresh uv.lock
	$(UV) lock

format: ## Apply Ruff fixes and formatting to the template tests
	$(RUN) ruff check --fix .
	$(RUN) ruff format .

lint: ## Lint the template tests
	$(RUN) ruff format --check .
	$(RUN) ruff check .

typecheck: ## Type-check the template tests
	$(RUN) ty check tests

test: ## Generate every project variant and check it, end to end
	$(RUN) pytest

test-fast: ## Render-only tests, without the end-to-end quality gates
	$(RUN) pytest -m "not slow"

check: lint typecheck test ## Everything above

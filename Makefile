.PHONY: install dev test lint format typecheck docker-up docker-down demo clean help worker migrate upgrade check-env

install: ## Install shared-core and project dependencies
	pip install -e ../shared-core
	pip install -r requirements.txt

dev: ## Start the FastAPI development server
	python src/main.py

test: ## Run unit tests with pytest
	pytest

lint: ## Lint source code with ruff
	ruff check .

format: ## Auto-format source code with ruff
	ruff format .

typecheck: ## Static type checking with pyright
	pyright src/

docker-up: ## Start PostgreSQL and Redis containers
	docker compose up -d

docker-down: ## Stop all Docker containers
	docker compose down

demo: ## Run the demonstration script
	python examples/run_demo.py

worker: ## Start the Celery worker
	celery -A src.worker worker --loglevel=info

migrate: ## Generate a new Alembic migration
	alembic revision --autogenerate -m "auto"

upgrade: ## Apply all pending Alembic migrations
	alembic upgrade head

check-env: ## Validate .env file against .env.example
	@python -c "import os; from pathlib import Path; \
	env = Path('.env'); \
	example = Path('.env.example'); \
	if not env.exists(): \
		print('WARNING: .env file not found. Copy .env.example to .env'); \
		exit(1); \
	if not example.exists(): \
		print('WARNING: .env.example not found'); \
		exit(0); \
	env_keys = set(); \
	example_keys = set(); \
	with open('.env') as f: \
		for line in f: \
			line = line.strip(); \
			if line and not line.startswith('#') and '=' in line: \
				env_keys.add(line.split('=')[0].strip()); \
	with open('.env.example') as f: \
		for line in f: \
			line = line.strip(); \
			if line and not line.startswith('#') and '=' in line: \
				example_keys.add(line.split('=')[0].strip()); \
	missing = example_keys - env_keys; \
	if missing: \
		print('WARNING: Missing keys in .env: ' + ', '.join(sorted(missing))); \
	else: \
		print('.env file is valid — all keys present.')"

clean: ## Remove caches and temporary files
	python -c "import shutil, pathlib; [shutil.rmtree(p, ignore_errors=True) for p in pathlib.Path('.').rglob('__pycache__')]; shutil.rmtree('.pytest_cache', ignore_errors=True); shutil.rmtree('.ruff_cache', ignore_errors=True); shutil.rmtree('.mypy_cache', ignore_errors=True)"

help: ## Show this help message
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-15s\033[0m %s\n", $$1, $$2}'

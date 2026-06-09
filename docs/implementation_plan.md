# Implementation Plan - Operator Systems Template

This document details the step-by-step technical implementation plan and development milestones for **Operator Systems Template**.

---

## 1. Project Goal
Standardization template for Python-based microservices in the operator showcase ecosystem, establishing baseline setups for CI, linting, formatting, testing, container management, and observability.

---

## 2. Architecture & Component Map

The repository is structured as a standalone project conforming to operator workspace standards. The core module responsibilities are mapped below:

### 2.1 File Map & Responsibilities
* **`src/main.py`**: FastAPI HTTP server with `/health` and `/health/worker` endpoints, request logging middleware, CORS, startup validation, lifespan handler.
* **`src/config.py`**: Configuration management reading from local `.env` files and extending shared-core configs.
* **`src/errors.py`**: Global application error handlers registering exception types to shared-core error patterns.
* **`src/worker.py`**: Celery app with background task scaffold.
* **`src/telemetry.py`**: OpenTelemetry tracing scaffold (activated by `OTEL_ENDPOINT` env var).
* **`tests/conftest.py`**: Shared pytest fixtures with mock database and Redis.
* **`Dockerfile`**: Multi-stage container build, installs shared-core from sibling directory.
* **`alembic/`**: Database migration scaffold using shared-core's `Base` metadata.
* **`.pre-commit-config.yaml`**: Pre-commit hooks for ruff and pyright.

### 2.2 Shared Core Dependencies
This service imports standard layers from `shared-core` (sibling dependency library):
* `shared_core.config.BaseAppConfig`: Settings parsing, reading configs from `.env`.
* `shared_core.database.DatabaseManager`: SQL database engine instantiation and session factories.
* `shared_core.redis.RedisManager`: Caching connections and health checks.
* `shared_core.logging.setup_logging`: Structured log formats and correlation ID tracing.
* `shared_core.logging.RequestLoggingMiddleware`: Automatic request/response logging.
* `shared_core.errors.BaseApplicationError`: Exception mapping and global handlers.
* `shared_core.health.check_health`: Standardized health check aggregation.

---

## 3. Database Schema & Data Models

### 3.1 Data Schema
None in the base template, but pre-seeds standard config hooks for PostgreSQL and Redis settings using `shared-core`. Alembic scaffold configured with `shared_core.database.Base` metadata for downstream migration generation.

### 3.2 Redis Storage & Caching Patterns
* Caching: Utilizing `@cache` decorator with prefix keys.
* Concurrency: Lock critical tasks using `RedisLock` context managers.

---

## 4. Step-by-Step Implementation Sequence

The project development checklist is ordered into six milestones:

- `[x]` **Milestone 1 (Design): Align configurations and directories to standards.**
- `[x]` **Milestone 2 (Skeleton): Write basic FastAPI app, setup logs, register error handlers.**
- `[x]` **Milestone 3 (Core Loop): Verify Makefile targets (lint, format, test, dev, worker, help).**
- `[x]` **Milestone 4 (Reliability): Configure CI pipeline via GitHub Actions with pyright.**
- `[x]` **Milestone 5 (Showcase): Embed runnable demo template in `examples/run_demo.py`.**
- `[x]` **Milestone 6 (Publish): Populate docs folder with project outline, API docs stubs.**

---

## 5. Standard Makefile & Developer Commands

```bash
make install          # Set up virtual environment and local editable package
make dev              # Boot the microservice API server locally
make test             # Run local pytest test suites
make lint             # Execute Ruff checks
make format           # Standardize style formatting
make typecheck        # Verify static types (Pyright)
make docker-up        # Spawn isolated local PostgreSQL and Redis service containers
make docker-down      # Teardown the isolated local containers stack
make demo             # Execute the runnable demo workflow
make worker           # Start the Celery worker
make migrate          # Generate a new Alembic migration
make upgrade          # Apply all pending Alembic migrations
make check-env        # Validate .env against .env.example
make help             # Show all available targets with descriptions
make clean            # Remove caches and temporary files (cross-platform)
```

---

## 6. Verification & Testing Plan

### 6.1 Automated Tests
* **Core Logic Verification**: Verify baseline test client returning 200 on `/health` checking DB/Redis pools.
* **Background Tasks**: Verify Celery `sample_background_task` returns correct results.
* **Type Safety & Style**: Run `make typecheck` and `make lint` as a pipeline validation hook.
* **Mock Environments**: Utilize `MockDatabase` and `MockRedisClient` inside `tests/conftest.py` to assert correct lifecycle transactions without depending on live network services.

### 6.2 Manual Verification
* Deploy local PostgreSQL and Redis containers with `make docker-up`.
* Execute the runnable script demo `make demo` and review Loguru stdout records.
* Verify `/health` returns version and uptime, `/health/worker` reports Celery status.
* Verify `make migrate` generates Alembic revisions, `make upgrade` applies them.
* Verify `make check-env` validates `.env` configuration.

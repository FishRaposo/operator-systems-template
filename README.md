> **Archived.** This repository is kept as a historical reference and is no longer maintained.
> For current work, see the [portfolio](https://fishraposo.github.io).

---

# Operator Systems Template

![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.100%2B-009688)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-pgvector%20pg16-336791)
![Redis](https://img.shields.io/badge/Redis-7--alpine-DC382D)
![Ruff](https://img.shields.io/badge/lint-ruff-FCC21B)
![License: MIT](https://img.shields.io/badge/license-MIT-green)

**The canonical project template from which every showcase repository is forked.**

## Why This Exists

Building 10+ production-style repositories from scratch means making hundreds of small tooling decisions — formatter config, directory layout, Docker services, CI pipeline structure, Makefile targets, error handling patterns — and making them *consistently*. Inconsistency across repos is the fastest way to make a portfolio look like an accident instead of a system.

This template solves that by encoding every structural decision once. New projects copy this repo and customize the application layer while inheriting a battle-tested skeleton: identical linting rules, identical CI workflows, identical Docker Compose topology, identical health check patterns. When a convention changes here, it propagates to every downstream project.

## What It Demonstrates

- **Standardized project scaffolding** — every Python project starts with the same directory layout, config files, and Makefile targets, eliminating "how do I run this?" friction
- **Reproducible local environments** — Docker Compose with pgvector and Redis provides identical infrastructure across all projects with a single `make docker-up`
- **Consistent CI/CD pipeline** — GitHub Actions workflow running ruff lint, ruff format check, and pytest on every push and PR
- **Shared library integration** — seamless dependency on `shared-core` for config, database, redis, logging, and error handling via editable install
- **Health check pattern** — a `/health` endpoint that probes both PostgreSQL and Redis, returning structured dependency status
- **Structured error handling** — global exception handler mapping `BaseApplicationError` subclasses to JSON responses with error codes
- **Celery worker scaffold** — pre-configured Celery app using Redis as broker/backend, ready for project-specific task definitions

## Architecture

```mermaid
graph TD
    subgraph Template["operator-systems-template"]
        M["src/main.py<br/>FastAPI App"] --> HC["/health endpoint"]
        M --> EH["Error Handler<br/>application_error_handler"]
        HC --> DB["DatabaseManager<br/>(shared_core.database)"]
        HC --> RD["RedisManager<br/>(shared_core.redis)"]
        W["src/worker.py<br/>Celery App"] --> RD2["Redis Broker"]
        M --> CFG["AppConfig<br/>(extends BaseAppConfig)"]
    end

    subgraph Infra["Docker Compose"]
        PG["pgvector/pgvector:pg16<br/>Port 5432"]
        RS["redis:7-alpine<br/>Port 6379"]
    end

    subgraph SharedCore["shared-core"]
        SC_CFG["config.py<br/>BaseAppConfig"]
        SC_DB["database.py<br/>DatabaseManager"]
        SC_RD["redis.py<br/>RedisManager"]
        SC_LOG["logging.py<br/>setup_logging"]
        SC_ERR["errors.py<br/>BaseApplicationError"]
    end

    DB --> PG
    RD --> RS
    RD2 --> RS
    CFG --> SC_CFG
    DB --> SC_DB
    RD --> SC_RD
    M --> SC_LOG
    EH --> SC_ERR
```

## Tech Stack

| Component | Choice | Justification |
|-----------|--------|---------------|
| **Language** | Python 3.10+ | Consistent across all showcase projects; broad ML/AI ecosystem |
| **Web Framework** | FastAPI ≥ 0.100 | Async-ready, Pydantic-native, auto-generated OpenAPI docs |
| **Config** | pydantic-settings ≥ 2.0 | Type-safe `.env` loading with validation; `BaseAppConfig` in shared-core |
| **Database** | PostgreSQL 16 (pgvector) | Production-grade relational DB; pgvector enables vector search in downstream projects |
| **Cache / Broker** | Redis 7 Alpine | Lightweight cache and Celery message broker |
| **Task Queue** | Celery ≥ 5.3 | Battle-tested distributed task queue for background work |
| **ORM** | SQLAlchemy ≥ 2.0 | Mature ORM with connection pooling (`pool_pre_ping=True`) |
| **Logging** | Loguru ≥ 0.7 | Structured, colorized logging with service-name tagging |
| **HTTP Client** | httpx ≥ 0.24 | Async-capable HTTP client for external API calls |
| **Lint / Format** | ruff ≥ 0.1 | Fast Python linter + formatter (rules: E, W, F, I, C, B; line-length 88) |
| **Type Checking** | pyright ≥ 1.1 | Static type analysis in basic mode |
| **Testing** | pytest ≥ 7.0 | Standard test runner with verbose output |
| **Shared Library** | shared-core | Config, database, redis, logging, and error modules shared across all repos |

## Local Setup

```bash
## 1. Enter the project directory
cd operator-systems-template

## 2. Create and activate a virtual environment
python -m venv .venv
.venv\Scripts\activate        # Windows
## source .venv/bin/activate   # Linux/macOS

## 3. Copy environment variables
cp .env.example .env

## 4. Start infrastructure containers
make docker-up

## 5. Install dependencies (installs shared-core first)
make install

## 6. Run the development server
make dev
## → FastAPI at http://localhost:8000
## → Health check at http://localhost:8000/health
```

## Demo

```bash
make demo
## Runs examples/run_demo.py — a skeleton placeholder that logs initialization.
## Downstream projects replace this with project-specific demo workflows.
```

**Expected output:**
```
INFO | Initializing Showcase Demo...
INFO | Demo successfully run! This is a skeleton placeholder.
```

## Tests

```bash
make test
```

The test suite (`tests/test_core.py`) validates:
- **Health endpoint availability** — `GET /health` returns `200`
- **Response structure** — JSON body contains `status` and `dependencies` keys
- Tests run without requiring live database/Redis connections (the health check gracefully handles offline dependencies)

## API Reference

| Method | Path | Description | Response |
|--------|------|-------------|----------|
| `GET` | `/health` | Service health with dependency probes | `{"status": "healthy\|degraded", "service": "...", "dependencies": {"database": "online\|offline", "redis": "online\|offline"}}` |

## Configuration

All configuration is loaded via `AppConfig` (extending `BaseAppConfig` from shared-core) using pydantic-settings. Values come from environment variables or `.env` file.

| Variable | Default | Description |
|----------|---------|-------------|
| `APP_NAME` | `operator-systems-template` | Service identifier used in logs and health responses |
| `ENV` | `development` | Runtime environment (`development`, `staging`, `production`) |
| `DEBUG` | `true` | Enables uvicorn auto-reload when running via `make dev` |
| `LOG_LEVEL` | `INFO` | Loguru log level (`DEBUG`, `INFO`, `WARNING`, `ERROR`) |
| `DATABASE_URL` | `postgresql+psycopg://postgres:postgres@localhost:5432/postgres` | SQLAlchemy connection string |
| `REDIS_URL` | `redis://localhost:6379/0` | Redis connection string (also used as Celery broker) |
| `OPENAI_API_KEY` | `None` | Optional — used by downstream projects |
| `ANTHROPIC_API_KEY` | `None` | Optional — used by downstream projects |
| `GITHUB_TOKEN` | `None` | Optional — used by downstream projects |

## How to Create a New Project From This Template

1. **Copy the directory:**
   ```bash
   cp -r operator-systems-template my-new-project
   ```
2. **Update identifiers:**
   - `pyproject.toml` → change `name` and `description`
   - `.env.example` → set `APP_NAME=my-new-project`
   - `docker-compose.yml` → rename `container_name` prefixes from `template_` to your project
3. **Customize the source:**
   - `src/config.py` → add project-specific config fields to `AppConfig`
   - `src/main.py` → add project-specific routes and middleware
   - `src/worker.py` → replace `sample_background_task` with real tasks
   - `src/errors.py` → add project-specific error classes
4. **Add project-specific dependencies** to `requirements.txt`
5. **Write project docs** in `docs/` — use the existing files as starting templates
6. **Update `AGENTS.md`** with project-specific module descriptions

## Known Limitations

- **`shared-core` install path is relative** — `pip install -e ../shared-core` assumes a sibling directory structure; GitHub Actions CI cannot resolve this without a monorepo checkout or private PyPI
- **No authentication** — the `/health` endpoint is unauthenticated; downstream projects must add auth middleware
- **No database migrations** — Alembic is not configured; `DatabaseManager.create_tables()` uses `metadata.create_all()` which is fine for dev but not production
- **No container for the app itself** — Docker Compose only runs infrastructure (Postgres, Redis); the FastAPI app runs on the host
- **Celery worker has no real tasks** — `sample_background_task` is a placeholder that adds two integers
- **CI does not run type checking** — `pyright` is available locally via `make typecheck` but is not included in the GitHub Actions workflow

## Roadmap

See [docs/roadmap.md](docs/roadmap.md) for the full phased plan.

- **Phase 0 (Complete):** Skeleton with Makefile, Docker Compose, CI, docs structure, health endpoint
- **Phase 1:** Add Alembic migration scaffold, Dockerfile for the app, structured request/response logging
- **Phase 2:** Pre-commit hooks, test fixtures for database/Redis, Makefile help target
- **Phase 3:** Template generation CLI or cookiecutter integration
---

Built by [Vinícius Raposo](https://fishraposo.github.io) — more work, and contact for fixed-price engagements.

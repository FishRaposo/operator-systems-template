# AGENTS.md — operator-systems-template

## What This Is

The canonical template repository from which all 10 downstream showcase projects are forked. This is **not** a standalone application — it is a structural blueprint providing the Makefile, Docker Compose stack, CI workflow, linter/formatter/typechecker configuration, docs folder scaffolding, and a minimal FastAPI app with a `/health` endpoint. Changes made here define the baseline inherited by every other project in the portfolio. Treat modifications carefully: anything added or changed here should be propagated to downstream repos that haven't diverged.

## Commands

```bash
make install          # pip install -e ../shared-core && pip install -r requirements.txt
make dev              # python src/main.py (FastAPI on :8000 with auto-reload if DEBUG=true)
make test             # pytest (runs tests/test_core.py)
make lint             # ruff check .
make format           # ruff format .
make typecheck        # pyright src/
make docker-up        # docker compose up -d (Postgres pgvector:pg16 + Redis 7)
make docker-down      # docker compose down
make demo             # python examples/run_demo.py (placeholder logging)
make clean            # remove __pycache__, .pytest_cache, .mypy_cache, .ruff_cache, *.pyc
```

## Entry Point

`src/main.py` — creates a FastAPI app (`app`) with a single `GET /health` endpoint. On startup:
1. Loads `AppConfig` (from `src/config.py`, extends `shared_core.config.BaseAppConfig`)
2. Calls `shared_core.logging.setup_logging(level=config.LOG_LEVEL, service_name=config.APP_NAME)`
3. Creates `DatabaseManager(config.DATABASE_URL)` and `RedisManager(config.REDIS_URL)`
4. Registers `application_error_handler` for all `BaseApplicationError` subclasses

The `/health` endpoint probes both PostgreSQL (via `session.execute(text("SELECT 1"))`) and Redis (via `redis_manager.ping()`), returning `"healthy"` or `"degraded"` status with per-dependency online/offline flags.

Run with: `python src/main.py` or `make dev` → uvicorn on `0.0.0.0:8000`.

## Source Modules

| File | Purpose |
|------|---------|
| `src/main.py` | FastAPI app, health check endpoint, dependency initialization |
| `src/config.py` | `AppConfig(BaseAppConfig)` — project-specific config (currently empty, subclassed by downstream projects) |
| `src/errors.py` | `application_error_handler()` — converts `BaseApplicationError` → JSON response with `error`, `message`, `status` fields |
| `src/worker.py` | Celery app configured with Redis broker/backend, `sample_background_task(x, y)` placeholder |

## Docker Services

| Service | Image | Container Name | Port | Healthcheck |
|---------|-------|---------------|------|-------------|
| `postgres` | `pgvector/pgvector:pg16` | `template_postgres` | `5432` | `pg_isready -U postgres` every 5s |
| `redis` | `redis:7-alpine` | `template_redis` | `6379` | `redis-cli ping` every 5s |

Both use named volumes (`pgdata`, `redisdata`) for data persistence across restarts.

## Layout

```
operator-systems-template/
├── .env.example              # Template env vars (APP_NAME, DATABASE_URL, REDIS_URL, API keys)
├── .github/workflows/ci.yml  # CI: ruff check, ruff format --check, pytest
├── .gitignore                # Python, IDE, cache ignores
├── AGENTS.md                 # This file
├── LICENSE                   # MIT
├── Makefile                  # 10 standard targets (install, dev, test, lint, format, typecheck, docker-up/down, demo, clean)
├── README.md                 # Project documentation
├── docker-compose.yml        # pgvector:pg16 + redis:7-alpine
├── docs/
│   ├── architecture.md       # System architecture and component map
│   ├── design-decisions.md   # ADR-format design choices
│   ├── failure-modes.md      # Operational failure catalog
│   ├── roadmap.md            # Phased development plan
│   └── security.md           # Security boundaries and practices
├── examples/
│   └── run_demo.py           # Placeholder demo script (loguru output only)
├── pyproject.toml            # Package metadata, Python ≥3.10, core deps
├── pyrightconfig.json        # Pyright: basic mode, include src/, Python 3.10
├── pytest.ini                # pytest: testpaths=tests, verbose
├── requirements.txt          # All runtime + dev deps pinned with minimums
├── ruff.toml                 # Rules: E,W,F,I,C,B; line-length 88; double quotes
├── src/
│   ├── config.py             # AppConfig extends BaseAppConfig
│   ├── errors.py             # Global error handler
│   ├── main.py               # FastAPI app entry point
│   └── worker.py             # Celery worker scaffold
└── tests/
    └── test_core.py          # Health endpoint test (TestClient)
```

## Current State

**Functional skeleton.** The `/health` endpoint works end-to-end when Docker services are running. The Celery worker starts but only contains a trivial placeholder task. The demo script logs a message and exits. All Makefile targets work. CI workflow is complete but has a known issue with `shared-core` resolution in GitHub Actions (see design-decisions.md).

## Key Dependencies

Beyond shared-core, this template bundles:
- `fastapi` + `uvicorn` — web framework and ASGI server
- `sqlalchemy` — ORM and connection pooling
- `redis` — Redis client library
- `celery` — distributed task queue
- `loguru` — structured logging
- `httpx` — HTTP client (available for downstream use)
- `pyyaml` — YAML parsing (available for downstream use)
- `pydantic` + `pydantic-settings` — data validation and config management

## When to Update This AGENTS.md

Update when:
- Makefile targets are added, removed, or renamed
- Docker Compose services change (new service, port change, image upgrade)
- CI workflow steps change (new checks, different Python version)
- New files are added to `src/` (new modules, new entry points)
- `requirements.txt` gets project-specific additions
- The template structure diverges from what downstream projects expect
- A convention is established that all downstream projects should follow

**Propagation rule:** Any structural change here should be evaluated for propagation to downstream repos. Check the workspace-level `AGENTS.md` and `workspace-map.md` for the full project list.

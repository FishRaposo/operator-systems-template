# Architecture Overview

This document describes the standard architecture that `operator-systems-template` provides to all downstream showcase projects. Every project in the portfolio inherits this baseline and extends it with project-specific components.

## System Overview

The template defines a three-tier service topology: a **FastAPI HTTP layer** handling synchronous requests, a **Celery worker layer** processing asynchronous background tasks, and a **shared infrastructure layer** providing PostgreSQL (with pgvector) and Redis via Docker Compose. All three tiers share configuration through `AppConfig`, which extends `shared_core.config.BaseAppConfig` using pydantic-settings.

At the template level, only the HTTP layer is meaningful — it serves a single `/health` endpoint that probes database and cache connectivity. Downstream projects add domain-specific routes, worker tasks, and database models on top of this foundation.

## Component Map

| Module | Responsibility | Key Classes / Functions |
|--------|---------------|------------------------|
| `src/main.py` | HTTP entry point; creates FastAPI app, initializes infrastructure managers, registers error handlers, defines `/health` | `app` (FastAPI instance), `health_check()`, `config` (AppConfig), `db_manager` (DatabaseManager), `redis_manager` (RedisManager) |
| `src/config.py` | Project-specific configuration | `AppConfig(BaseAppConfig)` — currently a pass-through; downstream projects add fields here |
| `src/errors.py` | Global exception-to-JSON mapping | `application_error_handler(request, exc)` — converts any `BaseApplicationError` to `{"error", "message", "status"}` JSON |
| `src/worker.py` | Celery application and task definitions | `celery_app` (Celery instance), `sample_background_task(x, y)` — placeholder |
| `shared_core/config.py` | Base configuration with env loading | `BaseAppConfig(BaseSettings)` — loads from `.env`, defines APP_NAME, DATABASE_URL, REDIS_URL, LOG_LEVEL, API keys |
| `shared_core/database.py` | SQLAlchemy engine and session management | `DatabaseManager` — creates engine with `pool_pre_ping=True`, provides `get_session()` generator, `create_tables()` |
| `shared_core/redis.py` | Redis client with lazy initialization | `RedisManager` — lazy `client` property, `ping()` for health checks |
| `shared_core/logging.py` | Structured logging setup | `setup_logging(level, service_name)` — configures loguru with timestamped, colorized, service-tagged format |
| `shared_core/errors.py` | Exception hierarchy | `BaseApplicationError`, `DatabaseError`, `ConfigurationError`, `ExternalAPIError`, `ValidationError` |

## Data Flow

### Health Check (Synchronous)

```mermaid
sequenceDiagram
    participant Client
    participant FastAPI as src/main.py<br/>FastAPI App
    participant DBMgr as DatabaseManager<br/>(shared_core)
    participant PG as PostgreSQL<br/>(Docker)
    participant RedisMgr as RedisManager<br/>(shared_core)
    participant Redis as Redis<br/>(Docker)

    Client->>FastAPI: GET /health
    FastAPI->>DBMgr: SessionLocal() context
    DBMgr->>PG: SELECT 1
    PG-->>DBMgr: OK / Error
    DBMgr-->>FastAPI: db_healthy = True/False
    FastAPI->>RedisMgr: ping()
    RedisMgr->>Redis: PING
    Redis-->>RedisMgr: PONG / Error
    RedisMgr-->>FastAPI: redis_healthy = True/False
    FastAPI-->>Client: {"status": "healthy|degraded", "dependencies": {...}}
```

### Background Task (Template Pattern)

```mermaid
sequenceDiagram
    participant API as FastAPI App
    participant Redis as Redis Broker
    participant Worker as Celery Worker<br/>src/worker.py

    API->>Redis: celery_app.send_task("sample_background_task", args=[x, y])
    Redis->>Worker: Dispatch task
    Worker->>Worker: Execute sample_background_task(x, y)
    Worker->>Redis: Store result (x + y)
    Note over API,Worker: Downstream projects replace<br/>sample_background_task with real logic
```

## Storage Model

The template itself does not define any database tables. It provides:

- **SQLAlchemy `Base`** — a `declarative_base()` instance from `shared_core.database` that downstream projects use to define ORM models
- **`DatabaseManager.create_tables()`** — calls `Base.metadata.create_all()` to create all registered tables
- **pgvector extension** — available via the `pgvector/pgvector:pg16` Docker image; downstream projects (e.g., `rag-evaluation-lab`, `personal-knowledge-base-os`) use this for vector similarity search

Downstream projects define their own models by importing `Base` and calling `db_manager.create_tables()` at startup.

## Background Jobs

The Celery worker (`src/worker.py`) is pre-configured with:

| Setting | Value | Rationale |
|---------|-------|-----------|
| Broker | Redis (from `REDIS_URL`) | Single Redis instance serves both caching and task brokering |
| Backend | Redis (from `REDIS_URL`) | Task results stored in Redis for fast retrieval |
| Serializer | JSON | Human-readable, language-agnostic serialization |
| Timezone | UTC | Consistent timestamps across environments |

To start the worker: `celery -A src.worker worker --loglevel=info`

Downstream projects add tasks by defining new `@celery_app.task` functions in `src/worker.py` or in separate task modules.

## External Dependencies

| Dependency | Required | Purpose |
|------------|----------|---------|
| Docker + Docker Compose | Required | Runs PostgreSQL and Redis containers |
| `shared-core` sibling directory | Required | Provides `BaseAppConfig`, `DatabaseManager`, `RedisManager`, `setup_logging`, error classes |
| Python 3.10+ | Required | Minimum language version for all projects |

No external network APIs are called by the template itself. The `.env.example` includes placeholders for `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, and `GITHUB_TOKEN`, but these are consumed only by downstream projects.

## Failure Handling

The template establishes the following error propagation pattern:

```mermaid
graph TD
    EXC["Exception raised in handler"] --> ISA{"Is BaseApplicationError?"}
    ISA -->|Yes| AEH["application_error_handler()<br/>src/errors.py"]
    AEH --> JSON["JSONResponse<br/>{error, message, status}"]
    ISA -->|No| DEFAULT["FastAPI default handler<br/>500 Internal Server Error"]

    subgraph Error Hierarchy
        BAE["BaseApplicationError (500)"]
        BAE --> DBE["DatabaseError (500)"]
        BAE --> CFE["ConfigurationError (500)"]
        BAE --> EAE["ExternalAPIError (502)"]
        BAE --> VE["ValidationError (400)"]
    end
```

- **Database connectivity:** `pool_pre_ping=True` on the SQLAlchemy engine causes connection validation before each use, preventing stale-connection errors
- **Redis connectivity:** `RedisManager.ping()` catches `redis.RedisError` and returns `False` instead of raising, allowing graceful degradation
- **Health endpoint:** Never crashes — catches all exceptions from both probes and reports `"degraded"` status

## Security Boundaries

See [security.md](security.md) for the full security baseline. Key architectural boundaries:

- **No authentication on `/health`** — deliberate for the template; downstream projects add auth middleware
- **Secrets loaded from environment** — never hardcoded, never committed (`.env` is in `.gitignore`)
- **Database credentials are local-only defaults** — `postgres:postgres` is the Docker Compose default; production deployments must override via environment
- **No CORS configuration** — downstream projects configure CORS based on their frontend requirements

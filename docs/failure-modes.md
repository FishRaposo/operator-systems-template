# Failure Modes & Mitigation

This reference list details potential operational failures affecting the template baseline and, by inheritance, all downstream showcase projects. Each entry analyzes the root cause, system impact, detection protocols, current mitigations, and production recommendations.

---

## 1. Database Connectivity Failure

- **Cause**: PostgreSQL container is not running (`make docker-up` not executed), network partition between host and Docker, or the container is in a crash loop.
- **Impact**: The `/health` endpoint reports `"database": "offline"` and overall status `"degraded"`. Any downstream routes that depend on `db_manager.get_session()` will fail with `sqlalchemy.exc.OperationalError`. The Celery worker is unaffected unless tasks perform database operations.
- **Detection**:
  - `GET /health` returns `{"status": "degraded", "dependencies": {"database": "offline"}}`.
  - Application logs show SQLAlchemy connection timeout errors.
  - Docker: `docker compose ps` shows postgres container as unhealthy or exited.
- **Mitigation**: `DatabaseManager` creates the engine with `pool_pre_ping=True`, which validates connections before use and automatically discards stale connections. The health check wraps the probe in a `try/except` so the endpoint itself never crashes.
- **Future Fix**: Add connection retry with exponential backoff on startup (currently the app starts even if the database is unreachable). Add Docker Compose `depends_on` with `condition: service_healthy` to prevent the app from starting before PostgreSQL is ready.

---

## 2. Redis Connectivity Failure

- **Cause**: Redis container is not running, port 6379 is occupied by another process, or Redis is out of memory.
- **Impact**: The `/health` endpoint reports `"redis": "offline"` and status `"degraded"`. Celery workers cannot receive tasks (Redis is the broker). Any downstream caching logic fails silently if using the `RedisManager.ping()` pattern.
- **Detection**:
  - `GET /health` returns `{"status": "degraded", "dependencies": {"redis": "offline"}}`.
  - Celery workers log `redis.exceptions.ConnectionError` and enter retry loops.
  - `docker compose ps` shows redis container as unhealthy.
- **Mitigation**: `RedisManager.ping()` catches `redis.RedisError` and returns `False` instead of raising. The lazy client initialization (`@property`) avoids connection errors at import time.
- **Future Fix**: Add a Redis health check to the Celery worker startup. Implement a circuit breaker pattern for cache operations so downstream projects can fall back to database reads when Redis is unavailable.

---

## 3. Celery Worker Not Running

- **Cause**: The Celery worker process was never started (`celery -A src.worker worker --loglevel=info` not executed), or it crashed due to an unhandled exception in a task.
- **Impact**: Tasks enqueued via `celery_app.send_task()` pile up in Redis and are never processed. The FastAPI app continues to accept requests and enqueue tasks, giving the impression that work is being done when it is not. No task result is ever written.
- **Detection**:
  - Redis list length for the Celery default queue grows continuously (`redis-cli LLEN celery`).
  - No Celery worker heartbeat in logs.
  - `celery -A src.worker inspect active` returns no workers.
- **Mitigation**: The template includes the worker scaffold (`src/worker.py`) and Redis health checks, but does not include worker liveness monitoring. Downstream projects are expected to start the worker as a separate process.
- **Future Fix**: Add a `make worker` target to the Makefile. Add a `/health/worker` endpoint that checks Celery worker availability via `celery_app.control.inspect().ping()`. In Docker Compose, add a worker service with restart policy.

---

## 4. shared-core Not Installed

- **Cause**: Developer ran `pip install -r requirements.txt` without first running `pip install -e ../shared-core`, or the `shared-core` directory is not at the expected sibling path.
- **Impact**: `ImportError: No module named 'shared_core'` on any import — the application cannot start at all. Every module in `src/` depends on shared-core (`config.py` imports `BaseAppConfig`, `main.py` imports `DatabaseManager`, `RedisManager`, `setup_logging`, `BaseApplicationError`).
- **Detection**:
  - Immediate `ImportError` or `ModuleNotFoundError` when running `python src/main.py`, `pytest`, or any Makefile target that executes Python.
  - `pip show shared-core` returns "not found".
- **Mitigation**: `make install` runs `pip install -e ../shared-core` as its first step, before `pip install -r requirements.txt`. The README and AGENTS.md both document this requirement prominently.
- **Future Fix**: Add a `conftest.py` or startup check that produces a human-readable error message ("shared-core not found — run `make install` from the project directory") instead of a raw ImportError. For CI, implement a monorepo checkout action or publish shared-core to a private index.

---

## 5. Port Conflicts on 5432 or 6379

- **Cause**: Another PostgreSQL or Redis instance (or another project's Docker Compose stack) is already bound to port 5432 or 6379 on the host.
- **Impact**: `docker compose up -d` fails with `Bind for 0.0.0.0:5432 failed: port is already allocated`. The infrastructure containers cannot start, and the application reports all dependencies as offline.
- **Detection**:
  - `docker compose up` prints a port binding error.
  - `netstat -an | findstr 5432` (Windows) or `lsof -i :5432` (Unix) shows the conflicting process.
- **Mitigation**: Each project's `docker-compose.yml` uses the same default ports (5432, 6379), which means only one project's infrastructure can run at a time. This is by design for simplicity — developers work on one project at a time.
- **Future Fix**: Allow port overrides via environment variables in `docker-compose.yml` (e.g., `${POSTGRES_PORT:-5432}:5432`). Add a `make docker-status` target that checks for port conflicts before attempting to start containers.

---

## 6. `.env` File Missing or Misconfigured

- **Cause**: Developer did not copy `.env.example` to `.env`, or the `.env` file contains malformed values (e.g., `DATABASE_URL=not-a-valid-url`).
- **Impact**: With no `.env` file, `BaseAppConfig` falls back to its hardcoded defaults (which work with the default Docker Compose stack). With a malformed `.env`, pydantic-settings raises `ValidationError` at startup, preventing the application from starting.
- **Detection**:
  - Startup crash with pydantic `ValidationError` in the traceback.
  - Application connects to the wrong database or Redis instance because defaults were used unintentionally.
- **Mitigation**: `BaseAppConfig` defines sensible defaults for all fields (`DATABASE_URL`, `REDIS_URL`, `LOG_LEVEL`, etc.), so the application works out of the box with Docker Compose defaults even without a `.env` file. `extra="ignore"` in the model config prevents crashes from unrecognized env vars.
- **Future Fix**: Add a startup validation step that logs a warning if no `.env` file is found. Add a `make check-env` target that validates `.env` against `.env.example` for missing or empty required fields.

---

## 7. CI Pipeline Fails on shared-core Resolution

- **Cause**: GitHub Actions checks out only the current repository, not the sibling `shared-core` directory. The CI workflow has a conditional `if [ -d "../shared-core" ]; then pip install -e ../shared-core; fi`, which silently skips the install.
- **Impact**: All imports from `shared_core` fail, causing every test and lint check to fail. The CI pipeline is effectively non-functional for projects that import from shared-core (which is all of them).
- **Detection**:
  - CI job fails with `ModuleNotFoundError: No module named 'shared_core'`.
  - The "Install dependencies" step shows `shared-core` install was skipped.
- **Mitigation**: Currently, CI is run primarily for local validation (`make test`, `make lint`). The CI workflow is a template that documents the intended pipeline but requires modification before real CI use.
- **Future Fix**: Options under consideration: (1) Monorepo checkout action that clones both repos, (2) publish shared-core to a private PyPI index, (3) use git submodules, (4) inline shared-core as a package within each repo for CI only.

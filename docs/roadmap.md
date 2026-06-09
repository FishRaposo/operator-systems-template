# Project Roadmap

This roadmap covers improvements to the template itself — the structural skeleton inherited by all downstream showcase projects. Changes here are high-leverage: they improve every project at once.

---

## MVP (Completed)

The template provides a fully functional baseline:

- [x] **Makefile with 10 standard targets** — `install`, `dev`, `test`, `lint`, `format`, `typecheck`, `docker-up`, `docker-down`, `demo`, `clean`
- [x] **Docker Compose stack** — `pgvector/pgvector:pg16` on :5432, `redis:7-alpine` on :6379, both with health checks and named volumes
- [x] **FastAPI app with `/health` endpoint** — probes PostgreSQL and Redis, returns structured status JSON
- [x] **shared-core integration** — `AppConfig(BaseAppConfig)`, `DatabaseManager`, `RedisManager`, `setup_logging`, `BaseApplicationError` hierarchy
- [x] **Error handling** — global `application_error_handler` mapping `BaseApplicationError` → JSON responses
- [x] **Celery worker scaffold** — configured with Redis broker/backend, `sample_background_task` placeholder
- [x] **CI pipeline** — `.github/workflows/ci.yml` running `ruff check`, `ruff format --check`, `pytest`
- [x] **Tooling configuration** — `ruff.toml` (E,W,F,I,C,B; 88 chars; double quotes), `pyrightconfig.json` (basic mode), `pytest.ini` (verbose, testpaths=tests)
- [x] **Documentation scaffold** — `docs/` with architecture.md, design-decisions.md, failure-modes.md, roadmap.md, security.md
- [x] **Test scaffold** — `tests/test_core.py` with health endpoint test using `TestClient`
- [x] **Demo scaffold** — `examples/run_demo.py` with loguru placeholder output

---

## Display-Ready

Improvements needed to make the template itself a showcase-quality repository:

- [ ] **Dockerfile for the application** — multi-stage build (`python:3.10-slim`) that runs the FastAPI app inside a container, with `docker-compose.yml` updated to include the app service alongside postgres and redis
- [ ] **Alembic migration scaffold** — `alembic.ini` + `alembic/` directory with initial migration template; downstream projects generate migrations from their SQLAlchemy models
- [ ] **`make worker` target** — starts the Celery worker (`celery -A src.worker worker --loglevel=info`) for projects that use background tasks
- [ ] **`make help` target** — auto-generates target descriptions from Makefile comments (e.g., `## Install dependencies` above each target)
- [ ] **Test fixtures for infrastructure** — `conftest.py` with reusable fixtures for test database sessions and Redis clients, using the actual Docker services or lightweight fakes
- [ ] **Request/response logging middleware** — FastAPI middleware that logs method, path, status code, and latency for every request using loguru
- [ ] **Startup validation** — check that shared-core is installed and that Docker services are reachable before accepting requests, with clear error messages

---

## Future Improvements

Stretch goals that would improve developer experience but are not required for the showcase:

- [ ] **Pre-commit hooks** — `.pre-commit-config.yaml` with ruff check, ruff format, and pyright, running automatically on `git commit`
- [ ] **Pyright in CI** — add `pyright src/` step to `.github/workflows/ci.yml` (currently local-only via `make typecheck`)
- [ ] **Environment variable validation Makefile target** — `make check-env` that validates `.env` against `.env.example` for missing or empty required fields
- [ ] **Docker Compose port overrides** — use `${POSTGRES_PORT:-5432}:5432` syntax so multiple projects can run infrastructure simultaneously
- [ ] **Health check enhancements** — add version info, uptime, and optional `/health/worker` endpoint for Celery worker status
- [ ] **Structured JSON logging mode** — toggle between human-readable (dev) and JSON (production) log formats via `LOG_FORMAT` env var
- [ ] **OpenTelemetry integration scaffold** — tracing setup that downstream projects can activate by setting `OTEL_ENDPOINT`
- [ ] **CORS middleware template** — configurable CORS setup with environment-driven allowed origins

---

## Intentionally Not Building

These are explicitly out of scope for the template:

- **Kubernetes manifests** — the showcase targets local Docker Compose; k8s deployment is a post-showcase concern
- **Terraform / IaC** — no cloud infrastructure provisioning; all services run locally
- **Authentication / authorization framework** — each downstream project has different auth needs; the template provides no auth and each project adds its own
- **API versioning** — premature for a showcase portfolio; downstream projects can add `/v1/` prefixes if needed
- **Cookiecutter / copier integration** — a template generation tool would be nice but adds complexity; `cp -r` with manual renaming is sufficient for 10 projects
- **Monorepo tooling** — the projects are independent repos sharing conventions, not a monorepo with shared build infrastructure

# Design Decisions

This document records the key architectural and tooling choices made for the operator-systems-template, the canonical skeleton from which all showcase projects are derived. These decisions define the baseline conventions that every downstream project inherits.

---

## Decision 1: Shared Core as an Editable Sibling Package

- **Context**: Every project in the portfolio needs the same boilerplate — database connection management (`DatabaseManager`), Redis client wrappers (`RedisManager`), structured logging (`setup_logging`), configuration loading (`BaseAppConfig`), and a common error hierarchy (`BaseApplicationError`). Without centralization, these would be copy-pasted across 10+ repos, leading to drift and duplicated bug fixes.
- **Options**:
  1. Duplicate utility modules into each repository
  2. Publish `shared-core` to a private PyPI and pin versions
  3. Keep `shared-core` as a local sibling directory, installed via `pip install -e ../shared-core`
- **Choice**: Option 3 — local editable install.
- **Tradeoff**: Zero publishing overhead and instant cross-project iteration during development. But the relative path `../shared-core` breaks in isolated CI environments (GitHub Actions cannot resolve sibling directories without a monorepo checkout). This is a known gap documented in the root `AGENTS.md` and will be resolved before repos go public (via monorepo checkout action, git submodule, or workspace-level `pip install`).

---

## Decision 2: Docker Compose for Local Infrastructure

- **Context**: Every project requires PostgreSQL and Redis running locally. Developers should not need to install and configure these services natively on their machines, and configurations must be identical across all projects.
- **Options**:
  1. Require host-installed PostgreSQL and Redis with manual configuration
  2. Use Docker Compose with pre-configured containers and health checks
  3. Use Testcontainers or in-memory fakes for development
- **Choice**: Option 2 — `docker-compose.yml` with `pgvector/pgvector:pg16` and `redis:7-alpine`.
- **Tradeoff**: Guarantees reproducibility — `make docker-up` gives every developer identical infrastructure with health checks, named volumes for persistence, and consistent port mappings. Requires Docker installed on the host, which adds a system dependency. The pgvector image is chosen over plain postgres because multiple downstream projects (rag-evaluation-lab, personal-knowledge-base-os) require vector similarity search, and using the same image everywhere avoids image sprawl.

---

## Decision 3: Makefile Over Shell Scripts or Task Runners

- **Context**: Each project needs a consistent interface for common operations — install, run, test, lint, format, typecheck, docker up/down, demo, clean. The interface must be discoverable and self-documenting.
- **Options**:
  1. Shell scripts in a `scripts/` directory (e.g., `scripts/install.sh`, `scripts/test.sh`)
  2. A Python-based task runner like `invoke` or `nox`
  3. A `Makefile` with phony targets
  4. npm-style `scripts` in `pyproject.toml` (via `pdm` or `hatch`)
- **Choice**: Option 3 — Makefile with 10 standard targets.
- **Tradeoff**: Makefiles are universally available on Linux/macOS (and via `make` on Windows with Git Bash or WSL), require no Python-specific tooling to invoke, and are instantly readable. The downside is that `make` is not natively available on Windows PowerShell — but since Docker is already a requirement, developers on Windows are expected to have Git Bash or WSL. The 10 targets (`install`, `dev`, `test`, `lint`, `format`, `typecheck`, `docker-up`, `docker-down`, `demo`, `clean`) are identical across all projects, meaning a developer who knows one project can immediately operate any other.

---

## Decision 4: Ruff as the Sole Linter and Formatter

- **Context**: Python projects historically require multiple tools for code quality — `flake8` for linting, `isort` for import sorting, `black` for formatting, plus optional extras like `pylint` or `bandit`. Managing configuration and version pinning across 10+ repos for 3-4 tools is a maintenance burden.
- **Options**:
  1. Traditional stack: flake8 + isort + black (separate configs, separate CI steps)
  2. Ruff for linting, Black for formatting (two tools, partially overlapping config)
  3. Ruff for both linting and formatting (single tool, single config file)
- **Choice**: Option 3 — ruff handles both `ruff check .` and `ruff format .` with a single `ruff.toml`.
- **Tradeoff**: Ruff is 10-100x faster than the traditional stack and consolidates configuration into one file. The rule set (`E`, `W`, `F`, `I`, `C`, `B`) covers pycodestyle, pyflakes, isort, comprehensions, and bugbear — a pragmatic baseline that catches real bugs without drowning in style nitpicks. Double-quote enforcement (`quote-style = "double"`) and 88-character line length match Black's defaults, making it a drop-in replacement. The risk is vendor lock-in to a single tool, but ruff's rules are standard pycodestyle/pyflakes identifiers, so migration back to individual tools is straightforward.

---

## Decision 5: Pyright Over Mypy for Type Checking

- **Context**: Static type checking catches entire classes of bugs before tests run. Both `mypy` and `pyright` are mature options for Python type analysis.
- **Options**:
  1. mypy — the de facto standard, mature but slow on large codebases
  2. pyright — faster, used by Pylance in VS Code, stricter defaults
  3. No type checking — rely on tests and code review
- **Choice**: Option 2 — pyright in `basic` mode via `pyrightconfig.json`.
- **Tradeoff**: Pyright is faster than mypy and integrates natively with VS Code's Pylance extension, giving developers real-time feedback. The `basic` mode is less strict than `strict`, accepting more gradual typing patterns — appropriate for a portfolio where some modules use dynamic patterns (e.g., Celery task decorators, SQLAlchemy models). The config explicitly sets `pythonVersion: "3.10"` and `useLibraryCodeForTypes: true` to maximize inference accuracy. Type checking is available via `make typecheck` but is not yet in the CI pipeline — a deliberate choice to avoid blocking PRs on type errors during early development.

---

## Decision 6: pydantic-settings for Configuration Management

- **Context**: Every project needs to load configuration from environment variables and `.env` files, with validation and type coercion. The configuration model must be extensible — downstream projects need to add project-specific fields without duplicating the base setup.
- **Options**:
  1. `os.environ` lookups with manual parsing and validation
  2. `python-dotenv` with a custom config class
  3. `pydantic-settings` with `BaseSettings` inheritance
- **Choice**: Option 3 — `BaseAppConfig(BaseSettings)` in shared-core, extended by `AppConfig(BaseAppConfig)` in each project.
- **Tradeoff**: pydantic-settings provides type validation, default values, `.env` file loading, and `extra="ignore"` handling out of the box. The inheritance pattern (`AppConfig → BaseAppConfig → BaseSettings`) means every project gets `DATABASE_URL`, `REDIS_URL`, `LOG_LEVEL`, and API key fields for free, and can add project-specific fields (e.g., `CHUNK_SIZE`, `MODEL_NAME`) by simply declaring them in `AppConfig`. The cost is a dependency on pydantic v2 and pydantic-settings, but both are already required by FastAPI.

---

## Decision 7: Structured Error Hierarchy With Global Handler

- **Context**: API errors need to be returned as structured JSON with consistent fields (`error`, `message`, `status`), not as raw Python tracebacks. Different error types should map to appropriate HTTP status codes automatically.
- **Options**:
  1. Catch exceptions per-route and return `JSONResponse` manually
  2. Use FastAPI's `HTTPException` for everything
  3. Define a `BaseApplicationError` hierarchy in shared-core and register a single global exception handler
- **Choice**: Option 3 — `BaseApplicationError` with subclasses (`DatabaseError` → 500, `ValidationError` → 400, `ExternalAPIError` → 502), caught by `application_error_handler()` registered via `app.add_exception_handler()`.
- **Tradeoff**: Downstream projects can raise domain-specific errors (e.g., `raise ValidationError("Invalid chunk size")`) from anywhere in the call stack, and the global handler produces a consistent JSON response. No per-route error handling boilerplate. The downside is that unhandled non-`BaseApplicationError` exceptions still produce FastAPI's default 500 response — but this is intentional, as those represent genuine bugs that should be visible in logs rather than silently converted to friendly JSON.

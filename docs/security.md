# Security Boundaries & Rules - Template Baseline

This document defines the baseline security parameters, trust boundaries, and rules inherited by all downstream showcase projects built from this template.

---

## 1. Secrets Handling & Environment Configuration

- **Zero committed secrets**: No passwords, API keys, or private certificates may be committed to the repository.
- **Environment Isolation**: Local settings are managed via `.env` file (which is ignored by Git). The template includes `.env.example` defining empty placeholder keys.
- **Strict Configuration Schema**: Configuration values must be parsed and typed using Pydantic Settings models derived from `BaseAppConfig` in `shared-core`. Unconfigured or malformed keys must fail fast during application startup.

---

## 2. API Security and Input Validation

- **Pydantic Validation**: All API endpoints must enforce strict input type validation using Pydantic schemas. Raw dictionaries or unvalidated JSON input are prohibited to prevent schema-injection or type-confusion vulnerabilities.
- **Error Sanitization**: FastAPI exception handlers (mapped to `BaseApplicationError` from `shared-core`) must intercept raw traceback errors and return sanitized JSON responses to clients. Detailed error tracebacks must be logged to the server but never exposed via public endpoints.
- **CORS Configuration**: By default, cross-origin resource sharing (CORS) is disabled or restricted. Downstream projects requiring frontend integrations must explicitly configure allowed origins.

---

## 3. Database & Network Security Boundaries

- **Database Credentials**: PostgreSQL and pgvector database operations must run using dedicated credentials with the minimal privileges necessary.
- **Local Network Isolation**: In `docker-compose.yml`, services are bound to the host network on specific ports. Services should not expose internal ports (like databases or Redis) to the public internet.
- **No Raw SQL Execution**: Developers must use SQLAlchemy's ORM or expression builder to query databases. If raw SQL is required, parameterized bindings (`text("SELECT ... WHERE id = :id")`) are mandatory to mitigate SQL injection.

---

## 4. Third-Party Dependencies & CI/CD Safety

- **Ruff Compliance**: Ruff checks (`ruff check .`) are executed as part of pre-commit validation and CI. Any security-focused Ruff checks (like `S` for Bandit rules if configured) must pass.
- **CI Dependency Isolation**: Since `shared-core` is a sibling folder, GitHub actions checkout scripts should verify that the checkout steps don't download unverified packages or execute untrusted scripts outside of the container sandbox.
- **Requirements Locking**: All production dependencies must be locked with precise versions in `requirements.txt` to prevent dependency supply chain attacks.

---

## 5. Developer Guide for Inheriting Projects

When creating a new repository using this template:
1. Update `AGENTS.md` to detail project-specific access patterns and permissions.
2. If the project integrates external AI APIs (like OpenAI or Anthropic), add validation checks in the middleware or core setup to prevent API token overuse.
3. If the project performs file uploads or file processing, implement size limitations and MIME-type verification.

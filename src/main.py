import os
import time
from contextlib import asynccontextmanager
from importlib.metadata import PackageNotFoundError
from importlib.metadata import version as pkg_version

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger
from shared_core.database import DatabaseManager
from shared_core.errors import BaseApplicationError, application_error_handler
from shared_core.health import check_health
from shared_core.logging import RequestLoggingMiddleware, setup_logging
from shared_core.redis import RedisManager

from src.config import AppConfig

try:
    _app_version = pkg_version("operator-systems-template")
except PackageNotFoundError:
    _app_version = "0.1.0"

config = AppConfig()

if os.getenv("LOG_FORMAT", "").lower() == "json":
    import sys

    logger.remove()
    logger.add(sys.stdout, serialize=True)
else:
    setup_logging(level=config.LOG_LEVEL, service_name=config.APP_NAME)


@asynccontextmanager
async def lifespan(app: FastAPI):
    import importlib

    try:
        importlib.import_module("shared_core")
    except ImportError:
        logger.error(
            "shared-core not installed. Run 'make install' from the project directory."
        )
        raise RuntimeError("shared-core not installed") from None

    issues = AppConfig.validate_config()
    if issues:
        for issue in issues:
            logger.warning(
                "Config issue [%s]: %s — %s",
                issue["severity"],
                issue["field"],
                issue["message"],
            )

    from src.telemetry import setup_tracing

    instrumentor = setup_tracing(config.APP_NAME)
    if instrumentor:
        instrumentor.instrument_app(app)
        logger.info("OpenTelemetry tracing enabled")

    logger.info(f"Startup complete — {config.APP_NAME} ready")
    yield


app = FastAPI(title=config.APP_NAME, version=_app_version, lifespan=lifespan)

db_manager = DatabaseManager(
    config.DATABASE_URL,
    pool_size=config.DB_POOL_SIZE,
    max_overflow=config.DB_MAX_OVERFLOW,
    pool_timeout=config.DB_POOL_TIMEOUT,
)
redis_manager = RedisManager(config.REDIS_URL)

app.add_exception_handler(BaseApplicationError, application_error_handler)
app.add_middleware(RequestLoggingMiddleware)

origins = [o.strip() for o in config.CORS_ALLOWED_ORIGINS.split(",") if o.strip()]
if origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

start_time = time.time()


@app.get("/health")
def health_check():
    result = check_health(db_manager, redis_manager, config.APP_NAME)
    result["version"] = _app_version
    result["uptime_seconds"] = round(time.time() - start_time, 2)
    return result


@app.get("/health/worker")
def worker_health():
    try:
        from src.worker import celery_app

        inspect = celery_app.control.inspect()
        result = inspect.ping()
        workers_online = list(result.keys()) if result else []
        return {
            "status": "healthy" if workers_online else "degraded",
            "workers": workers_online,
        }
    except Exception:
        return {
            "status": "degraded",
            "workers": [],
            "error": "Cannot connect to Celery broker",
        }


if __name__ == "__main__":
    uvicorn.run("src.main:app", host="0.0.0.0", port=8000, reload=config.DEBUG)

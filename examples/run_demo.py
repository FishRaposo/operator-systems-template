"""Demonstrates the template baseline: config loading, health check, background task."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from loguru import logger
from shared_core.database import DatabaseManager
from shared_core.health import check_health
from shared_core.logging import setup_logging
from shared_core.redis import RedisManager

from src.config import AppConfig
from src.worker import sample_background_task


def run_demo():
    config = AppConfig()
    setup_logging(level="INFO", service_name="template-demo")

    logger.info("=== Operator Systems Template Demo ===")

    logger.info(
        "App: {} | Env: {} | Debug: {}",
        config.APP_NAME,
        config.ENV,
        config.DEBUG,
    )

    db = DatabaseManager(
        config.DATABASE_URL,
        pool_size=config.DB_POOL_SIZE,
        max_overflow=config.DB_MAX_OVERFLOW,
        pool_timeout=config.DB_POOL_TIMEOUT,
    )
    redis = RedisManager(config.REDIS_URL)
    health = check_health(db, redis, config.APP_NAME)
    logger.info(
        "Health: {} - DB: {} | Redis: {}",
        health["status"],
        health["dependencies"]["database"],
        health["dependencies"]["redis"],
    )

    logger.info("Testing Celery task...")
    result = sample_background_task(3, 7)
    logger.info("sample_background_task(3, 7) = {}", result)

    issues = AppConfig.validate_config()
    if issues:
        for i in issues:
            logger.warning(
                "Config issue [{}]: {} - {}",
                i["severity"],
                i["field"],
                i["message"],
            )
    else:
        logger.info("Config validation: all clear")

    logger.info("=== Demo Complete ===")


if __name__ == "__main__":
    run_demo()

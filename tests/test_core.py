from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient


def test_health_endpoint():
    mock_db = MagicMock()
    mock_redis = MagicMock()
    mock_redis.ping.return_value = True

    with (
        patch("src.main.db_manager", mock_db),
        patch("src.main.redis_manager", mock_redis),
    ):
        from src.main import app

        with TestClient(app) as client:
            response = client.get("/health")
            assert response.status_code == 200
            data = response.json()
            assert "status" in data
            assert "dependencies" in data
            assert "database" in data["dependencies"]
            assert "redis" in data["dependencies"]


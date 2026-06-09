import pytest
from fastapi.testclient import TestClient
from shared_core.testing import MockDatabase, MockRedisClient

from src.main import app


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def mock_db():
    db = MockDatabase()
    yield db


@pytest.fixture
def mock_redis():
    return MockRedisClient()

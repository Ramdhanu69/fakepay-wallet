import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


@pytest.fixture
def settings() -> Settings:
    """App settings pointing at the test database, never the real one."""
    settings = Settings()
    if not (settings.test_database_url or "").endswith("/wallet_test"):
        pytest.exit("TEST_DATABASE_URL must point at wallet_test", returncode=1)
    return settings.model_copy(update={"database_url": settings.test_database_url})


@pytest.fixture
def client(settings):
    with TestClient(create_app(settings)) as client:
        yield client

from pathlib import Path

import pytest
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import text

from alembic import command
from app.config import Settings
from app.db import make_engine, make_session_factory
from app.main import create_app
from app.models import Base


@pytest.fixture(scope="session")
def settings() -> Settings:
    """App settings pointing at the test database, never the real one."""
    settings = Settings()
    if not (settings.test_database_url or "").endswith("/wallet_test"):
        pytest.exit("TEST_DATABASE_URL must point at wallet_test", returncode=1)
    return settings.model_copy(update={"database_url": settings.test_database_url})


@pytest.fixture(scope="session")
def engine(settings):
    """Migrate the test database once per run."""
    config = Config(Path(__file__).parents[1] / "alembic.ini")
    config.attributes["url"] = settings.database_url
    command.upgrade(config, "head")

    engine = make_engine(settings.database_url)
    yield engine
    engine.dispose()


@pytest.fixture(autouse=True)
def empty_tables(engine):
    # truncate instead of rolling back: concurrency tests need real commits
    tables = ", ".join(table.name for table in Base.metadata.sorted_tables)
    with engine.begin() as connection:
        connection.execute(text(f"TRUNCATE {tables} RESTART IDENTITY"))


@pytest.fixture
def session(engine):
    with make_session_factory(engine)() as session:
        yield session


@pytest.fixture
def client(settings):
    with TestClient(create_app(settings)) as client:
        yield client

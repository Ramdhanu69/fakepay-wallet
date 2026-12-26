import socket
import threading
import time
from pathlib import Path

import httpx
import pytest
import uvicorn
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import text

from alembic import command
from app.config import Settings
from app.db import make_engine, make_session_factory
from app.main import create_app
from app.models import Base, User
from app.security import create_access_token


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


def add_user(session, settings, email) -> dict[str, str]:
    """Add a user and return their auth header. Skips the slow password hash and login."""
    user = User(email=email, password_hash="unused")
    session.add(user)
    session.commit()
    token = create_access_token(user.id, settings.jwt_secret.get_secret_value())
    session.commit()  # reading user.id opened a transaction
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def alice(session, settings):
    return add_user(session, settings, "alice@example.com")


@pytest.fixture
def bob(session, settings):
    return add_user(session, settings, "bob@example.com")


@pytest.fixture
def live_client(settings):
    """A client for a real uvicorn server, so that requests really run in parallel."""
    server = uvicorn.Server(uvicorn.Config(create_app(settings), log_level="warning"))
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))  # any free port
        thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        while not server.started:
            assert thread.is_alive(), "uvicorn did not start"
            time.sleep(0.01)
        url = f"http://127.0.0.1:{sock.getsockname()[1]}"
        with httpx.Client(base_url=url, timeout=30) as client:
            yield client
        server.should_exit = True
        thread.join()

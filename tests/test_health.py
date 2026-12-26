from fastapi.testclient import TestClient

from app.main import create_app


def test_health_ok(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_503_when_database_is_unreachable(settings):
    # nothing listens on port 1
    broken = settings.model_copy(
        update={"database_url": "postgresql+psycopg://wallet:x@127.0.0.1:1/wallet_test"}
    )

    with TestClient(create_app(broken)) as client:
        response = client.get("/health")

    assert response.status_code == 503
    assert response.json() == {"detail": "database unavailable"}

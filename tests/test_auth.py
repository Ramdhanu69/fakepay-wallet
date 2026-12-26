from sqlalchemy import select

from app.models import User

PASSWORD = "correct horse"


def register(client, email="a@example.com", password=PASSWORD):
    return client.post("/auth/register", json={"email": email, "password": password})


def test_register_creates_user(client, session):
    response = register(client)

    assert response.status_code == 201
    assert response.json().keys() == {"id", "email", "created_at"}
    user = session.scalars(select(User)).one()
    assert response.json()["id"] == str(user.id)
    assert PASSWORD not in user.password_hash


def test_register_duplicate_email_rejected(client):
    register(client)

    response = register(client)

    assert response.status_code == 409
    assert response.json() == {"detail": "email already registered"}


def test_register_ignores_email_case(client):
    assert register(client, "Ann@Example.com").json()["email"] == "ann@example.com"
    assert register(client, "aNN@example.COM").status_code == 409


def test_register_short_password_rejected(client, session):
    assert register(client, password="1234567").status_code == 422
    assert session.scalars(select(User)).all() == []


def test_register_malformed_email_rejected(client):
    assert register(client, "not-an-email").status_code == 422

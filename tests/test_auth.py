from sqlalchemy import delete, select

from app.models import User
from app.security import decode_access_token
from app.services import auth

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


def login(client, email="a@example.com", password=PASSWORD):
    return client.post("/auth/token", data={"username": email, "password": password})


def test_login_returns_token_for_the_user(client, settings):
    user_id = register(client).json()["id"]

    response = login(client)

    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    secret = settings.jwt_secret.get_secret_value()
    assert str(decode_access_token(response.json()["access_token"], secret)) == user_id


def test_login_ignores_email_case(client):
    register(client)

    assert login(client, "A@Example.com").status_code == 200


def test_wrong_email_and_wrong_password_look_the_same(client):
    register(client)

    wrong_password = login(client, password="wrong horse")
    wrong_email = login(client, email="nobody@example.com")

    assert wrong_password.status_code == wrong_email.status_code == 401
    assert wrong_password.json() == wrong_email.json()
    assert wrong_password.headers["WWW-Authenticate"] == "Bearer"


def test_unknown_email_still_verifies_a_hash(client, monkeypatch):
    checked = []
    monkeypatch.setattr(auth, "verify_password", lambda *args: checked.append(args) or True)

    # even a password that matches the dummy hash must not log anyone in
    assert login(client, "nobody@example.com").status_code == 401
    assert checked == [(PASSWORD, auth.DUMMY_HASH)]


def test_login_with_nul_in_email_rejected(client):
    assert login(client, "a\x00@example.com").status_code == 401


def get_me(client, token):
    return client.get("/me", headers={"Authorization": f"Bearer {token}"})


def test_me_returns_the_caller(client):
    user = register(client).json()
    register(client, "b@example.com")

    response = get_me(client, login(client).json()["access_token"])

    assert response.status_code == 200
    assert response.json() == user


def test_me_without_token_rejected(client):
    response = client.get("/me")

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_me_with_bad_token_rejected(client):
    assert get_me(client, "not.a.token").status_code == 401


def test_me_for_deleted_user_rejected(client, session):
    register(client)
    token = login(client).json()["access_token"]
    session.execute(delete(User))
    session.commit()

    assert get_me(client, token).status_code == 401

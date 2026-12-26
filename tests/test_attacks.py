import uuid

import pytest
from helpers import assert_invariants, create_wallet, get_balance, send, top_up, with_key


def wallet_routes(client) -> list[tuple[str, str]]:
    """Every route that takes a wallet id, read from the app so new ones are included."""
    paths = client.app.openapi()["paths"]
    routes = [(method, path) for path in paths for method in paths[path] if "{wallet_id}" in path]
    assert len(routes) >= 3
    return routes


def call(client, method, path, wallet_id, headers):
    body = {"amount": 1} if method == "post" else None
    return client.request(method, path.format(wallet_id=wallet_id), json=body, headers=headers)


def test_every_wallet_route_hides_another_users_wallet(client, alice, bob, session):
    wallet_id = create_wallet(client, alice)
    top_up(client, alice, wallet_id, 100)

    for method, path in wallet_routes(client):
        assert call(client, method, path, wallet_id, with_key(alice)).is_success, path
        not_yours = call(client, method, path, wallet_id, with_key(bob))
        missing = call(client, method, path, uuid.uuid4(), with_key(bob))
        assert not_yours.status_code == missing.status_code == 404, path
        assert not_yours.json() == missing.json(), path

    stolen = send(client, bob, wallet_id, create_wallet(client, bob), 1)
    assert stolen.status_code == 404
    assert get_balance(client, alice, wallet_id) == 101  # only Alice's own top-ups
    assert_invariants(session)


def test_every_wallet_route_needs_a_token(client, alice):
    wallet_id = create_wallet(client, alice)

    for method, path in wallet_routes(client):
        assert call(client, method, path, wallet_id, with_key({})).status_code == 401, path
    assert send(client, {}, wallet_id, str(uuid.uuid4()), 1).status_code == 401
    assert client.get("/wallets").status_code == 401


@pytest.mark.parametrize(
    "body",
    [
        b'{"name": NaN}',
        b'{"name": 1e400}',
        b'{"name": "\\ud800"}',
        b'{"name": "main", "\\ud800": 1}',
    ],
)
def test_input_that_cannot_be_echoed_gets_a_422(client, alice, body):
    headers = alice | {"Content-Type": "application/json"}

    assert client.post("/wallets", content=body, headers=headers).status_code == 422


def test_rejected_password_is_not_echoed(client):
    response = client.post("/auth/register", json={"email": "a@example.com", "password": "hunter2"})

    assert response.status_code == 422
    assert "hunter2" not in response.text

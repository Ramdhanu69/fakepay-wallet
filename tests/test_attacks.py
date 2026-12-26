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


@pytest.mark.parametrize("bad_id", ["1", "not-a-uuid", "%00", "x" * 5000])
def test_malformed_wallet_id_rejected(client, alice, bad_id):
    for method, path in wallet_routes(client):
        assert call(client, method, path, bad_id, with_key(alice)).status_code == 422, path
    assert send(client, alice, bad_id, str(uuid.uuid4()), 1).status_code == 422
    assert send(client, alice, str(uuid.uuid4()), bad_id, 1).status_code == 422


def test_extra_fields_rejected(client, alice):
    wallet_id = create_wallet(client, alice)
    account = {"email": "a@example.com", "password": "long enough"}
    transfer = {"from_wallet_id": wallet_id, "to_wallet_id": str(uuid.uuid4()), "amount": 1}

    for path, body in {
        "/auth/register": account | {"id": str(uuid.uuid4())},
        "/wallets": {"name": "main", "owner_id": str(uuid.uuid4())},
        f"/wallets/{wallet_id}/topup": {"amount": 1, "balance": 1},
        "/transfers": transfer | {"user_id": str(uuid.uuid4())},
    }.items():
        response = client.post(path, json=body, headers=with_key(alice))
        assert response.status_code == 422, path
        assert response.json()["detail"][0]["type"] == "extra_forbidden", path


@pytest.mark.parametrize(
    ("path", "body"),
    [
        ("/wallets", {"name": "x" * 101}),
        ("/wallets", {"name": "nul \x00 byte"}),
        ("/auth/register", {"email": "x" * 250 + "@a.com", "password": "long enough"}),
        ("/auth/register", {"email": "a\x00@example.com", "password": "long enough"}),
        ("/auth/register", {"email": "a@example.com", "password": "x" * 129}),
    ],
)
def test_oversized_and_control_character_strings_rejected(client, alice, path, body):
    assert client.post(path, json=body, headers=alice).status_code == 422


@pytest.mark.parametrize("amount", [b"NaN", b"Infinity", b"9" * 5000, b"[" * 100_000, b'"\xff"'])
def test_unparsable_amount_changes_nothing(client, alice, amount):
    wallet_id = create_wallet(client, alice)
    headers = with_key(alice) | {"Content-Type": "application/json"}

    response = client.post(
        f"/wallets/{wallet_id}/topup", content=b'{"amount": ' + amount + b"}", headers=headers
    )

    assert response.status_code in (400, 422)
    assert get_balance(client, alice, wallet_id) == 0

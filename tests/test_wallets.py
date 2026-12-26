import uuid

import pytest
from helpers import create_wallet


def test_create_wallet_starts_empty(client, alice):
    response = client.post("/wallets", json={"name": " Groceries "}, headers=alice)

    assert response.status_code == 201
    assert response.json().keys() == {"id", "name", "balance", "created_at"}
    assert response.json()["name"] == "Groceries"
    assert response.json()["balance"] == 0


@pytest.mark.parametrize("body", [{}, {"name": "  "}, {"name": "main", "balance": 100}])
def test_create_wallet_with_bad_body_rejected(client, alice, body):
    assert client.post("/wallets", json=body, headers=alice).status_code == 422


def test_create_wallet_needs_a_token(client):
    assert client.post("/wallets", json={"name": "main"}).status_code == 401


def test_list_returns_only_own_wallets_oldest_first(client, alice, bob):
    ids = [create_wallet(client, alice, name) for name in ("one", "two")]
    create_wallet(client, bob)

    response = client.get("/wallets", headers=alice)

    assert response.status_code == 200
    assert [wallet["id"] for wallet in response.json()] == ids


def test_list_is_empty_without_wallets(client, alice):
    assert client.get("/wallets", headers=alice).json() == []


def test_get_own_wallet(client, alice):
    wallet_id = create_wallet(client, alice, "main")

    response = client.get(f"/wallets/{wallet_id}", headers=alice)

    assert response.status_code == 200
    assert response.json()["id"] == wallet_id
    assert response.json()["name"] == "main"


def test_other_users_wallet_looks_like_a_missing_one(client, alice, bob):
    wallet_id = create_wallet(client, alice)

    not_yours = client.get(f"/wallets/{wallet_id}", headers=bob)
    missing = client.get(f"/wallets/{uuid.uuid4()}", headers=bob)

    assert not_yours.status_code == missing.status_code == 404
    assert not_yours.json() == missing.json() == {"detail": "wallet not found"}

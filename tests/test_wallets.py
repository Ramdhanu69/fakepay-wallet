import pytest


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

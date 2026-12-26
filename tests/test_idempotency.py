import pytest
from helpers import assert_invariants, create_wallet, get_balance, send, top_up

from app.services.idempotency import hash_request


def test_hash_ignores_field_order():
    first = hash_request("POST", "/transfers", {"amount": 1, "to": "x"})
    second = hash_request("POST", "/transfers", {"to": "x", "amount": 1})

    assert first == second
    assert len(first) == 64


@pytest.mark.parametrize(
    "other",
    [
        ("PUT", "/transfers", {"amount": 1}),
        ("POST", "/wallets", {"amount": 1}),
        ("POST", "/transfers", {"amount": 2}),
        ("POST", "/transfers", {"amount": "1"}),
        ("POST", "/transfers", {"amount": 1, "note": None}),
    ],
)
def test_hash_changes_with_method_path_and_body(other):
    assert hash_request(*other) != hash_request("POST", "/transfers", {"amount": 1})


KEY = "key-00000001"


@pytest.fixture
def wallets(client, alice, bob):
    """Alice's wallet with 1000 paise and Bob's empty one."""
    source, target = create_wallet(client, alice), create_wallet(client, bob)
    top_up(client, alice, source, 1000)
    return source, target


def test_replayed_transfer_moves_money_once(client, alice, bob, session, wallets):
    source, target = wallets

    first = send(client, alice, source, target, 100, KEY)
    second = send(client, alice, source, target, 100, KEY)

    assert first.status_code == second.status_code == 201
    assert first.json() == second.json()
    assert "Idempotent-Replayed" not in first.headers
    assert second.headers["Idempotent-Replayed"] == "true"
    assert get_balance(client, alice, source) == 900
    assert get_balance(client, bob, target) == 100
    assert_invariants(session)


def test_same_key_with_a_different_body_rejected(client, alice, session, wallets):
    source, target = wallets
    send(client, alice, source, target, 100, KEY)

    response = send(client, alice, source, target, 101, KEY)

    assert response.status_code == 422
    assert get_balance(client, alice, source) == 900
    assert_invariants(session)

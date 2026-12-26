import uuid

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


def test_two_users_can_use_the_same_key(client, alice, bob, session, wallets):
    source, target = wallets
    top_up(client, bob, target, 500)

    from_alice = send(client, alice, source, target, 100, KEY)
    copied_by_bob = send(client, bob, source, target, 100, KEY)
    from_bob = send(client, bob, target, source, 50, KEY)

    assert from_alice.status_code == 201
    assert copied_by_bob.status_code == 404  # not a replay of Alice's response
    assert from_bob.status_code == 201
    assert "Idempotent-Replayed" not in from_bob.headers
    assert from_bob.json()["id"] != from_alice.json()["id"]
    assert get_balance(client, alice, source) == 950
    assert_invariants(session)


def test_stored_409_replays_even_after_a_top_up(client, alice, session, wallets):
    source, target = wallets
    first = send(client, alice, source, target, 2000, KEY)
    top_up(client, alice, source, 5000)

    second = send(client, alice, source, target, 2000, KEY)

    assert first.status_code == second.status_code == 409
    assert first.json() == second.json() == {"detail": "insufficient funds"}
    assert second.headers["Idempotent-Replayed"] == "true"
    assert get_balance(client, alice, source) == 6000
    assert_invariants(session)


def test_404_does_not_use_up_the_key(client, alice, wallets):
    source, target = wallets

    missing = send(client, alice, source, str(uuid.uuid4()), 100, KEY)
    retry = send(client, alice, source, target, 100, KEY)

    assert missing.status_code == 404
    assert retry.status_code == 201
    assert "Idempotent-Replayed" not in retry.headers
    assert get_balance(client, alice, source) == 900


def test_replayed_top_up_adds_money_once(client, alice, session, wallets):
    source, _ = wallets

    first = top_up(client, alice, source, 250, KEY)
    second = top_up(client, alice, source, 250, KEY)

    assert first.status_code == second.status_code == 201
    assert first.json() == second.json()
    assert second.headers["Idempotent-Replayed"] == "true"
    assert get_balance(client, alice, source) == 1250
    assert_invariants(session)


def test_top_up_key_is_tied_to_the_wallet(client, alice, wallets):
    source, _ = wallets
    other = create_wallet(client, alice)
    top_up(client, alice, source, 250, KEY)

    assert top_up(client, alice, other, 250, KEY).status_code == 422
    assert get_balance(client, alice, other) == 0

import uuid

import pytest
from helpers import assert_invariants, create_wallet, get_balance, send, top_up
from sqlalchemy import select

from app.models import Transfer


@pytest.fixture
def wallets(client, alice, bob):
    """Alice's wallet with 1000 paise and Bob's empty one."""
    source, target = create_wallet(client, alice), create_wallet(client, bob)
    top_up(client, alice, source, 1000)
    return source, target


def test_transfer_moves_money(client, alice, bob, session, wallets):
    source, target = wallets

    response = send(client, alice, source, target, 300)

    assert response.status_code == 201
    body = response.json()
    assert (body["from_wallet_id"], body["to_wallet_id"]) == (source, target)
    assert (body["amount"], body["balance"]) == (300, 700)
    assert get_balance(client, alice, source) == 700
    assert get_balance(client, bob, target) == 300
    assert_invariants(session)


def test_insufficient_funds_changes_nothing(client, alice, bob, session, wallets):
    source, target = wallets

    response = send(client, alice, source, target, 1001)

    assert response.status_code == 409
    assert response.json() == {"detail": "insufficient funds"}
    assert get_balance(client, alice, source) == 1000
    assert get_balance(client, bob, target) == 0
    assert session.scalars(select(Transfer).where(Transfer.from_wallet_id.is_not(None))).all() == []
    assert_invariants(session)


def test_cannot_send_from_another_users_wallet(client, alice, bob, wallets):
    source, target = wallets

    not_yours = send(client, bob, source, target, 100)
    missing_source = send(client, bob, str(uuid.uuid4()), target, 100)
    missing_target = send(client, alice, source, str(uuid.uuid4()), 100)

    for response in (not_yours, missing_source, missing_target):
        assert response.status_code == 404
        assert response.json() == {"detail": "wallet not found"}
    assert get_balance(client, alice, source) == 1000


def test_response_does_not_expose_the_recipients_balance(client, alice, bob, wallets):
    source, target = wallets
    top_up(client, bob, target, 54321)

    body = send(client, alice, source, target, 100).json()

    assert body.keys() == {
        "id",
        "from_wallet_id",
        "to_wallet_id",
        "amount",
        "balance",
        "created_at",
    }
    assert body["balance"] == 900  # the sender's


@pytest.mark.parametrize("key", [None, "", "7 chars", "x" * 129])
def test_missing_or_malformed_idempotency_key_rejected(client, alice, wallets, key):
    source, target = wallets
    headers = alice if key is None else alice | {"Idempotency-Key": key}
    body = {"from_wallet_id": source, "to_wallet_id": target, "amount": 100}

    response = client.post("/transfers", json=body, headers=headers)

    assert response.status_code == 400
    assert get_balance(client, alice, source) == 1000

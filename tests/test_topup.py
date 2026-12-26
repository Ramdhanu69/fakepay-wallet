import uuid

from helpers import create_wallet, get_balance, top_up
from sqlalchemy import select

from app.models import LedgerEntry, Transfer


def test_top_up_adds_money_and_a_ledger_entry(client, alice, session):
    wallet_id = create_wallet(client, alice)
    top_up(client, alice, wallet_id, 100)

    response = top_up(client, alice, wallet_id, 250)

    assert response.status_code == 201
    body = response.json()
    assert body["from_wallet_id"] is None
    assert body["to_wallet_id"] == wallet_id
    assert (body["amount"], body["balance"]) == (250, 350)
    assert get_balance(client, alice, wallet_id) == 350
    entry = session.scalars(select(LedgerEntry).order_by(LedgerEntry.id.desc())).first()
    assert str(entry.transfer_id) == body["id"]
    assert (entry.delta, entry.balance_after) == (250, 350)


def test_cannot_top_up_another_users_wallet(client, alice, bob, session):
    wallet_id = create_wallet(client, alice)

    not_yours = top_up(client, bob, wallet_id, 100)
    missing = top_up(client, bob, uuid.uuid4(), 100)

    assert not_yours.status_code == missing.status_code == 404
    assert not_yours.json() == missing.json()
    assert get_balance(client, alice, wallet_id) == 0
    assert session.scalars(select(Transfer)).all() == []


def test_top_up_over_the_limit_rejected(client, alice):
    wallet_id = create_wallet(client, alice)

    assert top_up(client, alice, wallet_id, 1_000_000).status_code == 201
    assert top_up(client, alice, wallet_id, 1_000_001).status_code == 422
    assert get_balance(client, alice, wallet_id) == 1_000_000

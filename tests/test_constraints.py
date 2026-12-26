import pytest
from sqlalchemy.exc import IntegrityError

from app.models import Transfer, User, Wallet


def add_user(session, email="a@example.com") -> User:
    user = User(email=email, password_hash="x")
    session.add(user)
    session.flush()
    return user


def add_wallet(session, balance=0, email="a@example.com") -> Wallet:
    wallet = Wallet(owner_id=add_user(session, email).id, name="main", balance=balance)
    session.add(wallet)
    session.flush()
    return wallet


def assert_violates(constraint, action):
    with pytest.raises(IntegrityError) as error:
        action()
    assert error.value.orig.diag.constraint_name == constraint


def test_negative_balance_rejected(session):
    assert_violates("ck_wallets_balance_not_negative", lambda: add_wallet(session, balance=-1))


def test_zero_amount_rejected(session):
    source = add_wallet(session, balance=100)
    target = add_wallet(session, email="b@example.com")
    session.add(Transfer(from_wallet_id=source.id, to_wallet_id=target.id, amount=0))

    assert_violates("ck_transfers_amount_positive", session.flush)


def test_self_transfer_rejected(session):
    wallet = add_wallet(session, balance=100)
    session.add(Transfer(from_wallet_id=wallet.id, to_wallet_id=wallet.id, amount=1))

    assert_violates("ck_transfers_different_wallets", session.flush)

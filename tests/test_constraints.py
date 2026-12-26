import pytest
from sqlalchemy.exc import IntegrityError

from app.models import User, Wallet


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

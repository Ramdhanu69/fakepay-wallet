import pytest
from sqlalchemy.exc import IntegrityError

from app.models import IdempotencyKey, LedgerEntry, Transfer, User, Wallet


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


def test_duplicate_email_rejected(session):
    add_user(session)

    assert_violates("uq_users_email", lambda: add_user(session))


def test_duplicate_idempotency_key_rejected(session):
    user = add_user(session)
    session.add(IdempotencyKey(user_id=user.id, key="key-0001", request_hash="x"))
    session.flush()
    session.expunge_all()  # so the second insert reaches the database
    session.add(IdempotencyKey(user_id=user.id, key="key-0001", request_hash="x"))

    assert_violates("pk_idempotency_keys", session.flush)


def add_transfer(session) -> Transfer:
    transfer = Transfer(to_wallet_id=add_wallet(session).id, amount=100)
    session.add(transfer)
    session.flush()
    return transfer


def add_entry(session, transfer, delta=100, balance_after=100) -> None:
    session.add(
        LedgerEntry(
            transfer_id=transfer.id,
            wallet_id=transfer.to_wallet_id,
            delta=delta,
            balance_after=balance_after,
        )
    )
    session.flush()


def test_zero_ledger_delta_rejected(session):
    transfer = add_transfer(session)

    assert_violates("ck_ledger_entries_delta_not_zero", lambda: add_entry(session, transfer, 0))


def test_negative_ledger_balance_rejected(session):
    transfer = add_transfer(session)

    assert_violates(
        "ck_ledger_entries_balance_after_not_negative",
        lambda: add_entry(session, transfer, balance_after=-1),
    )


def test_second_ledger_entry_for_same_transfer_and_wallet_rejected(session):
    transfer = add_transfer(session)
    add_entry(session, transfer)

    assert_violates("uq_ledger_entries_transfer_id_wallet_id", lambda: add_entry(session, transfer))

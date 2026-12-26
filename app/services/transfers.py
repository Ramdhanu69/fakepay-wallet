import uuid

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import LedgerEntry, Transfer, Wallet
from app.schemas import TransferCreate, TransferOut


def top_up(
    session: Session, user_id: uuid.UUID, wallet_id: uuid.UUID, amount: int
) -> tuple[int, dict]:
    """Add money inside the caller's transaction and return the status and body to store."""
    wallet = session.scalar(
        select(Wallet)
        .where(Wallet.id == wallet_id, Wallet.owner_id == user_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if wallet is None:
        raise HTTPException(404, "wallet not found")

    transfer = Transfer(to_wallet_id=wallet.id, amount=amount)
    wallet.balance += amount
    session.add(transfer)
    session.flush()  # the ledger entry refers to the transfer row
    session.add(
        LedgerEntry(
            transfer_id=transfer.id,
            wallet_id=wallet.id,
            delta=amount,
            balance_after=wallet.balance,
        )
    )
    result = TransferOut(
        id=transfer.id,
        from_wallet_id=None,
        to_wallet_id=wallet.id,
        amount=amount,
        balance=wallet.balance,
        created_at=transfer.created_at,
    )
    return 201, result.model_dump(mode="json")


def lock_wallets(session: Session, *wallet_ids: uuid.UUID) -> dict[uuid.UUID, Wallet]:
    """Lock wallets until the transaction ends and return them by id."""
    query = (
        select(Wallet)
        .where(Wallet.id.in_(wallet_ids))
        # always the same order, so opposite transfers cannot wait for each other
        .order_by(Wallet.id)
        .with_for_update()
        # overwrite any balance the session read before it got the lock
        .execution_options(populate_existing=True)
    )
    return {wallet.id: wallet for wallet in session.scalars(query)}


def transfer(session: Session, user_id: uuid.UUID, data: TransferCreate) -> tuple[int, dict]:
    """Move money inside the caller's transaction and return the status and body to store."""
    wallets = lock_wallets(session, data.from_wallet_id, data.to_wallet_id)
    source = wallets.get(data.from_wallet_id)
    target = wallets.get(data.to_wallet_id)
    if source is None or source.owner_id != user_id or target is None:
        raise HTTPException(404, "wallet not found")
    if source.balance < data.amount:
        return 409, {"detail": "insufficient funds"}

    transfer = Transfer(from_wallet_id=source.id, to_wallet_id=target.id, amount=data.amount)
    source.balance -= data.amount
    target.balance += data.amount
    session.add(transfer)
    session.flush()  # the ledger entries refer to the transfer row
    for wallet, delta in ((source, -data.amount), (target, data.amount)):
        session.add(
            LedgerEntry(
                transfer_id=transfer.id,
                wallet_id=wallet.id,
                delta=delta,
                balance_after=wallet.balance,
            )
        )
    result = TransferOut(
        id=transfer.id,
        from_wallet_id=source.id,
        to_wallet_id=target.id,
        amount=data.amount,
        balance=source.balance,
        created_at=transfer.created_at,
    )
    return 201, result.model_dump(mode="json")

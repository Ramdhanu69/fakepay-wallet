import uuid

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import LedgerEntry, Transfer, Wallet
from app.schemas import TransferOut


def top_up(session: Session, user_id: uuid.UUID, wallet_id: uuid.UUID, amount: int) -> TransferOut:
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
    # built before the commit: afterwards the balance may already have moved on
    result = TransferOut(
        id=transfer.id,
        from_wallet_id=None,
        to_wallet_id=wallet.id,
        amount=amount,
        balance=wallet.balance,
        created_at=transfer.created_at,
    )
    session.commit()
    return result

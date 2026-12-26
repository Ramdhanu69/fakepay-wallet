import uuid

from fastapi import HTTPException
from sqlalchemy import case, select
from sqlalchemy.orm import Session

from app.models import LedgerEntry, Transfer, Wallet
from app.schemas import EntryOut, WalletCreate


def create_wallet(session: Session, owner_id: uuid.UUID, data: WalletCreate) -> Wallet:
    wallet = Wallet(owner_id=owner_id, name=data.name)
    session.add(wallet)
    session.commit()
    return wallet


def list_wallets(session: Session, owner_id: uuid.UUID) -> list[Wallet]:
    query = select(Wallet).where(Wallet.owner_id == owner_id)
    return list(session.scalars(query.order_by(Wallet.created_at, Wallet.id)))


def get_owned_wallet(session: Session, owner_id: uuid.UUID, wallet_id: uuid.UUID) -> Wallet:
    query = select(Wallet).where(Wallet.id == wallet_id, Wallet.owner_id == owner_id)
    wallet = session.scalar(query)
    if wallet is None:
        # the same answer for "missing" and "not yours", so ids cannot be probed
        raise HTTPException(404, "wallet not found")
    return wallet


def list_entries(
    session: Session, owner_id: uuid.UUID, wallet_id: uuid.UUID, limit: int, before: int | None
) -> list[EntryOut]:
    """Return one page of a wallet's history, newest first."""
    get_owned_wallet(session, owner_id, wallet_id)
    counterparty = case(
        (Transfer.from_wallet_id == wallet_id, Transfer.to_wallet_id),
        else_=Transfer.from_wallet_id,
    )
    query = (
        select(
            LedgerEntry.id,
            LedgerEntry.transfer_id,
            counterparty.label("counterparty_wallet_id"),
            LedgerEntry.delta,
            LedgerEntry.balance_after,
            LedgerEntry.created_at,
        )
        .join(Transfer, Transfer.id == LedgerEntry.transfer_id)
        .where(LedgerEntry.wallet_id == wallet_id)
        .order_by(LedgerEntry.id.desc())
        .limit(limit)
    )
    # continue from an id instead of an offset, so new entries do not shift the pages
    if before is not None:
        query = query.where(LedgerEntry.id < before)
    return [EntryOut(**row) for row in session.execute(query).mappings()]

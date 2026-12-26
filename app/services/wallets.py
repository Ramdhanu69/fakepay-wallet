import uuid

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Wallet
from app.schemas import WalletCreate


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

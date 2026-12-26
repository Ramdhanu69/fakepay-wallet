import uuid

from sqlalchemy.orm import Session

from app.models import Wallet
from app.schemas import WalletCreate


def create_wallet(session: Session, owner_id: uuid.UUID, data: WalletCreate) -> Wallet:
    wallet = Wallet(owner_id=owner_id, name=data.name)
    session.add(wallet)
    session.commit()
    return wallet

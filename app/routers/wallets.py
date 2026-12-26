import uuid

from fastapi import APIRouter

from app.deps import CurrentUser, SessionDep
from app.models import Wallet
from app.schemas import WalletCreate, WalletOut
from app.services import wallets

router = APIRouter(prefix="/wallets", tags=["wallets"])


@router.post("", status_code=201, response_model=WalletOut)
def create_wallet(data: WalletCreate, user: CurrentUser, session: SessionDep) -> Wallet:
    return wallets.create_wallet(session, user.id, data)


@router.get("", response_model=list[WalletOut])
def list_wallets(user: CurrentUser, session: SessionDep) -> list[Wallet]:
    return wallets.list_wallets(session, user.id)


@router.get("/{wallet_id}", response_model=WalletOut)
def get_wallet(wallet_id: uuid.UUID, user: CurrentUser, session: SessionDep) -> Wallet:
    return wallets.get_owned_wallet(session, user.id, wallet_id)

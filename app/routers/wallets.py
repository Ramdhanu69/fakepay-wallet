import uuid

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from app.deps import CurrentUser, IdempotencyKeyHeader, SessionDep
from app.models import Wallet
from app.schemas import TopUpCreate, TransferOut, WalletCreate, WalletOut
from app.services import transfers, wallets
from app.services.idempotency import hash_request, run_once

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


@router.post("/{wallet_id}/topup", status_code=201, response_model=TransferOut)
def top_up(
    wallet_id: uuid.UUID,
    data: TopUpCreate,
    request: Request,
    user: CurrentUser,
    key: IdempotencyKeyHeader,
    session: SessionDep,
) -> JSONResponse:
    request_hash = hash_request(request.method, request.url.path, data.model_dump(mode="json"))
    return run_once(
        session,
        user.id,
        key,
        request_hash,
        lambda: transfers.top_up(session, user.id, wallet_id, data.amount),
    )

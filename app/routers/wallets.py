import uuid
from typing import Annotated

from fastapi import APIRouter, Query, Request
from fastapi.responses import JSONResponse

from app.deps import CurrentUser, IdempotencyKeyHeader, SessionDep
from app.models import Wallet
from app.schemas import (
    BAD_KEY,
    UNAUTHORIZED,
    WALLET_NOT_FOUND,
    EntryOut,
    TopUpCreate,
    TransferOut,
    WalletCreate,
    WalletOut,
)
from app.services import transfers, wallets
from app.services.idempotency import hash_request, run_once

router = APIRouter(prefix="/wallets", tags=["wallets"])


@router.post(
    "",
    status_code=201,
    response_model=WalletOut,
    summary="Create an empty wallet",
    responses=UNAUTHORIZED,
)
def create_wallet(data: WalletCreate, user: CurrentUser, session: SessionDep) -> Wallet:
    return wallets.create_wallet(session, user.id, data)


@router.get("", response_model=list[WalletOut], summary="List your wallets", responses=UNAUTHORIZED)
def list_wallets(user: CurrentUser, session: SessionDep) -> list[Wallet]:
    return wallets.list_wallets(session, user.id)


@router.get(
    "/{wallet_id}",
    response_model=WalletOut,
    summary="Show one of your wallets",
    responses=UNAUTHORIZED | WALLET_NOT_FOUND,
)
def get_wallet(wallet_id: uuid.UUID, user: CurrentUser, session: SessionDep) -> Wallet:
    return wallets.get_owned_wallet(session, user.id, wallet_id)


@router.post(
    "/{wallet_id}/topup",
    status_code=201,
    response_model=TransferOut,
    summary="Add fake money to your wallet",
    responses=BAD_KEY | UNAUTHORIZED | WALLET_NOT_FOUND,
)
def top_up(
    wallet_id: uuid.UUID,
    data: TopUpCreate,
    request: Request,
    user: CurrentUser,
    key: IdempotencyKeyHeader,
    session: SessionDep,
) -> JSONResponse:
    """Repeating a request with the same key returns the stored response, marked with
    `Idempotent-Replayed: true`. The same key with a different request is a 422."""
    request_hash = hash_request(request.method, request.url.path, data.model_dump(mode="json"))
    return run_once(
        session,
        user.id,
        key,
        request_hash,
        lambda: transfers.top_up(session, user.id, wallet_id, data.amount),
    )


@router.get(
    "/{wallet_id}/entries",
    summary="List a wallet's history, newest first",
    responses=UNAUTHORIZED | WALLET_NOT_FOUND,
)
def list_entries(
    wallet_id: uuid.UUID,
    user: CurrentUser,
    session: SessionDep,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    before: Annotated[int | None, Query(ge=1, le=2**63 - 1)] = None,
) -> list[EntryOut]:
    """For the next page, pass the last entry's id as `before`."""
    return wallets.list_entries(session, user.id, wallet_id, limit, before)

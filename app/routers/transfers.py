from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from app.deps import CurrentUser, IdempotencyKeyHeader, SessionDep
from app.schemas import TransferCreate, TransferOut
from app.services import transfers
from app.services.idempotency import hash_request, run_once

router = APIRouter(tags=["transfers"])


@router.post("/transfers", status_code=201, response_model=TransferOut)
def create_transfer(
    data: TransferCreate,
    request: Request,
    user: CurrentUser,
    key: IdempotencyKeyHeader,
    session: SessionDep,
) -> JSONResponse:
    request_hash = hash_request(request.method, request.url.path, data.model_dump(mode="json"))
    return run_once(
        session, user.id, key, request_hash, lambda: transfers.transfer(session, user.id, data)
    )

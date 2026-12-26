from fastapi import APIRouter

from app.deps import CurrentUser, SessionDep
from app.schemas import TransferCreate, TransferOut
from app.services import transfers

router = APIRouter(tags=["transfers"])


@router.post("/transfers", status_code=201)
def create_transfer(data: TransferCreate, user: CurrentUser, session: SessionDep) -> TransferOut:
    return transfers.transfer(session, user.id, data)

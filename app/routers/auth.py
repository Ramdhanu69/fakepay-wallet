from fastapi import APIRouter

from app.deps import SessionDep
from app.models import User
from app.schemas import UserCreate, UserOut
from app.services import auth

router = APIRouter(tags=["auth"])


@router.post("/auth/register", status_code=201, response_model=UserOut)
def register(data: UserCreate, session: SessionDep) -> User:
    return auth.register(session, data)

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import OAuth2PasswordRequestForm

from app.deps import CurrentUser, SessionDep
from app.models import User
from app.schemas import TokenOut, UserCreate, UserOut
from app.security import create_access_token
from app.services import auth

router = APIRouter(tags=["auth"])


@router.post("/auth/register", status_code=201, response_model=UserOut)
def register(data: UserCreate, session: SessionDep) -> User:
    return auth.register(session, data)


@router.post("/auth/token")
def login(
    form: Annotated[OAuth2PasswordRequestForm, Depends()], session: SessionDep, request: Request
) -> TokenOut:
    user = auth.authenticate(session, form.username, form.password)
    if user is None:
        raise HTTPException(401, "wrong email or password", headers={"WWW-Authenticate": "Bearer"})
    return TokenOut(access_token=create_access_token(user.id, request.app.state.jwt_secret))


@router.get("/me", response_model=UserOut)
def me(user: CurrentUser) -> User:
    return user

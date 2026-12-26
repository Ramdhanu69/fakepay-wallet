from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, Header, HTTPException, Request
from fastapi.security import OAuth2PasswordBearer
from jwt import InvalidTokenError
from sqlalchemy.orm import Session

from app.models import User
from app.security import decode_access_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/token")


def get_session(request: Request) -> Iterator[Session]:
    # services commit; anything left open here is rolled back
    with request.app.state.session_factory() as session:
        yield session


def get_current_user(request: Request, token: Annotated[str, Depends(oauth2_scheme)]) -> User:
    unauthorized = HTTPException(
        401, "invalid or expired token", headers={"WWW-Authenticate": "Bearer"}
    )
    try:
        user_id = decode_access_token(token, request.app.state.jwt_secret)
    except InvalidTokenError:
        raise unauthorized from None
    # Its own session, closed right away. Holding a connection here while the route waits
    # for a worker thread would let a burst of requests lock up the pool.
    with request.app.state.session_factory() as session:
        user = session.get(User, user_id)
    if user is None:
        raise unauthorized
    return user


SessionDep = Annotated[Session, Depends(get_session)]
CurrentUser = Annotated[User, Depends(get_current_user)]


def get_idempotency_key(
    idempotency_key: Annotated[
        str | None, Header(description="Required, 8 to 128 characters")
    ] = None,
) -> str:
    if idempotency_key is None or not 8 <= len(idempotency_key) <= 128:
        raise HTTPException(400, "Idempotency-Key header must be 8 to 128 characters")
    return idempotency_key


IdempotencyKeyHeader = Annotated[str, Depends(get_idempotency_key)]

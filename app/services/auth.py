from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import User
from app.schemas import UserCreate
from app.security import hash_password, verify_password

DUMMY_HASH = hash_password("stands in for users that do not exist")


def register(session: Session, data: UserCreate) -> User:
    user = User(email=data.email, password_hash=hash_password(data.password))
    session.add(user)
    try:
        session.commit()
    except IntegrityError:  # the unique email is the only constraint this can break
        raise HTTPException(409, "email already registered") from None
    return user


def authenticate(session: Session, email: str, password: str) -> User | None:
    user = None
    if "\x00" not in email:  # Postgres refuses text with NUL, even in a query
        user = session.scalar(select(User).where(User.email == email.strip().lower()))
    # verify something either way, so an unknown email takes as long as a wrong password
    password_ok = verify_password(password, user.password_hash if user else DUMMY_HASH)
    return user if password_ok else None

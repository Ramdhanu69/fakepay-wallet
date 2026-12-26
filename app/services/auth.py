from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import User
from app.schemas import UserCreate
from app.security import hash_password


def register(session: Session, data: UserCreate) -> User:
    user = User(email=data.email, password_hash=hash_password(data.password))
    session.add(user)
    try:
        session.commit()
    except IntegrityError:  # the unique email is the only constraint this can break
        raise HTTPException(409, "email already registered") from None
    return user

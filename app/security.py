import uuid
from datetime import UTC, datetime, timedelta

import jwt
from pwdlib import PasswordHash

ALGORITHM = "HS256"
TOKEN_LIFETIME = timedelta(minutes=30)

password_hasher = PasswordHash.recommended()  # Argon2id


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return password_hasher.verify(password, password_hash)


def create_access_token(user_id: uuid.UUID, secret: str) -> str:
    claims = {"sub": str(user_id), "exp": datetime.now(UTC) + TOKEN_LIFETIME}
    return jwt.encode(claims, secret, algorithm=ALGORITHM)


def decode_access_token(token: str, secret: str) -> uuid.UUID:
    """Return the user id, or raise jwt.InvalidTokenError."""
    # the algorithm list is fixed here, so the token header cannot choose "none"
    claims = jwt.decode(token, secret, algorithms=[ALGORITHM], options={"require": ["exp", "sub"]})
    try:
        return uuid.UUID(claims["sub"])
    except ValueError:
        raise jwt.InvalidTokenError("sub is not a user id") from None

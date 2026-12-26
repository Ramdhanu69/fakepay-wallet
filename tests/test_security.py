import uuid
from datetime import UTC, datetime, timedelta

import jwt
import pytest
from pydantic import ValidationError

from app.config import Settings
from app.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)

SECRET = "s" * 32
USER_ID = uuid.uuid4()


def test_password_hash_verifies_only_the_right_password():
    password_hash = hash_password("correct horse")

    assert verify_password("correct horse", password_hash)
    assert not verify_password("wrong horse", password_hash)


def test_password_hash_is_salted_argon2id():
    first, second = hash_password("correct horse"), hash_password("correct horse")

    assert first.startswith("$argon2id$")
    assert first != second


def assert_rejected(token):
    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token(token, SECRET)


def claims(**changes) -> dict:
    return {"sub": str(USER_ID), "exp": datetime.now(UTC) + timedelta(minutes=5)} | changes


def test_token_round_trip():
    assert decode_access_token(create_access_token(USER_ID, SECRET), SECRET) == USER_ID


def test_expired_token_rejected():
    expired = claims(exp=datetime.now(UTC) - timedelta(seconds=1))

    assert_rejected(jwt.encode(expired, SECRET, algorithm="HS256"))


def test_tampered_token_rejected():
    _, _, signature = create_access_token(USER_ID, SECRET).split(".")
    other = create_access_token(uuid.uuid4(), SECRET).split(".")

    assert_rejected(".".join([other[0], other[1], signature]))


def test_token_signed_with_another_secret_rejected():
    assert_rejected(create_access_token(USER_ID, "x" * 32))


def test_unsigned_token_rejected():
    assert_rejected(jwt.encode(claims(), None, algorithm="none"))


def test_token_with_another_hmac_algorithm_rejected():
    assert_rejected(jwt.encode(claims(), SECRET * 2, algorithm="HS512"))


@pytest.mark.parametrize("missing", ["exp", "sub"])
def test_token_without_required_claim_rejected(missing):
    incomplete = claims()
    del incomplete[missing]

    assert_rejected(jwt.encode(incomplete, SECRET, algorithm="HS256"))


def test_token_whose_subject_is_not_a_user_id_rejected():
    assert_rejected(jwt.encode(claims(sub="admin"), SECRET, algorithm="HS256"))


def test_short_jwt_secret_rejected():
    with pytest.raises(ValidationError):
        Settings(database_url="unused", jwt_secret="s" * 31)

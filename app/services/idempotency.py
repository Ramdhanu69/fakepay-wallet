import json
import uuid
from collections.abc import Callable
from hashlib import sha256

from fastapi import HTTPException
from fastapi.responses import JSONResponse
from sqlalchemy import update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models import IdempotencyKey


def hash_request(method: str, path: str, body: dict) -> str:
    """Identify a request by its content; the order of the body's fields does not matter."""
    return sha256(json.dumps([method, path, body], sort_keys=True).encode()).hexdigest()


def claim_key(session: Session, user_id: uuid.UUID, key: str, request_hash: str) -> bool:
    """Reserve the key for this transaction, or return False if it was already used.

    Waits here while another transaction holds the same key: if that one commits the key is
    used, if it rolls back this one gets it.
    """
    query = (
        insert(IdempotencyKey)
        .values(user_id=user_id, key=key, request_hash=request_hash)
        .on_conflict_do_nothing(index_elements=["user_id", "key"])
        .returning(IdempotencyKey.key)
    )
    return session.scalar(query) is not None


def get_used_key(
    session: Session, user_id: uuid.UUID, key: str, request_hash: str
) -> IdempotencyKey:
    """Return the stored response for a used key, or 422 if it belongs to another request."""
    used = session.get_one(IdempotencyKey, (user_id, key))
    if used.request_hash != request_hash:
        raise HTTPException(422, "Idempotency-Key was already used for a different request")
    return used


def store_response(
    session: Session, user_id: uuid.UUID, key: str, status_code: int, body: dict
) -> None:
    session.execute(
        update(IdempotencyKey)
        .where(IdempotencyKey.user_id == user_id, IdempotencyKey.key == key)
        .values(status_code=status_code, response_body=body)
    )


def run_once(
    session: Session,
    user_id: uuid.UUID,
    key: str,
    request_hash: str,
    action: Callable[[], tuple[int, dict]],
) -> JSONResponse:
    """Run the action and store its response in one transaction, or replay the stored one.

    The action returns a status and a body to keep. If it raises, everything is rolled back
    and the key stays unused.
    """
    with session.begin():
        if not claim_key(session, user_id, key, request_hash):
            used = get_used_key(session, user_id, key, request_hash)
            return JSONResponse(
                used.response_body, used.status_code, headers={"Idempotent-Replayed": "true"}
            )
        status_code, body = action()
        store_response(session, user_id, key, status_code, body)
    return JSONResponse(body, status_code)

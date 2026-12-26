import uuid
from datetime import datetime
from typing import Annotated, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

# control characters are refused: Postgres text cannot store NUL
Email = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        to_lower=True,
        max_length=254,
        pattern=r"^[^@\s\p{Cc}]+@[^@\s\p{Cc}]+$",
    ),
]


MAX_AMOUNT = 1_000_000  # paise

# strict: 1.0, "1" and true are not integers
Amount = Annotated[int, Field(strict=True, gt=0, le=MAX_AMOUNT)]


class RequestBody(BaseModel):
    model_config = ConfigDict(extra="forbid")


class UserCreate(RequestBody):
    email: Email
    password: str = Field(min_length=8, max_length=128)


class UserOut(BaseModel):
    id: uuid.UUID
    email: str
    created_at: datetime


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class WalletCreate(RequestBody):
    name: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True, min_length=1, max_length=100, pattern=r"^\P{Cc}+$"
        ),
    ]


class WalletOut(BaseModel):
    id: uuid.UUID
    name: str
    balance: int  # paise
    created_at: datetime


class TopUpCreate(RequestBody):
    amount: Amount


class TransferOut(BaseModel):
    id: uuid.UUID
    from_wallet_id: uuid.UUID | None  # null for a top-up
    to_wallet_id: uuid.UUID
    amount: int
    balance: int  # the caller's wallet after this transfer, never the recipient's
    created_at: datetime


class TransferCreate(RequestBody):
    from_wallet_id: uuid.UUID
    to_wallet_id: uuid.UUID
    amount: Amount

    @model_validator(mode="after")
    def wallets_differ(self) -> Self:
        if self.from_wallet_id == self.to_wallet_id:
            raise ValueError("cannot transfer to the same wallet")
        return self


class EntryOut(BaseModel):
    id: int
    transfer_id: uuid.UUID
    counterparty_wallet_id: uuid.UUID | None  # null for a top-up
    delta: int
    balance_after: int  # of the wallet being listed, never the counterparty's
    created_at: datetime


class ErrorOut(BaseModel):
    detail: str


# error responses shared by several routes, for the OpenAPI docs
UNAUTHORIZED = {401: {"model": ErrorOut, "description": "Missing, invalid or expired token"}}
WALLET_NOT_FOUND = {404: {"model": ErrorOut, "description": "No such wallet, or not yours"}}
BAD_KEY = {400: {"model": ErrorOut, "description": "Missing or malformed Idempotency-Key"}}

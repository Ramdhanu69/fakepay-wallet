import uuid
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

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

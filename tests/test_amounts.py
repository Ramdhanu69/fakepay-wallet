import uuid

import pytest
from pydantic import ValidationError

from app.schemas import MAX_AMOUNT, TopUpCreate, TransferCreate


@pytest.mark.parametrize("amount", ["1", "1000000"])
def test_whole_paise_accepted(amount):
    assert TopUpCreate.model_validate_json(f'{{"amount": {amount}}}').amount == int(amount)


@pytest.mark.parametrize(
    "amount",
    ["1.5", "1.0", "1e3", '"100"', "true", "null", "-1", "0", str(MAX_AMOUNT + 1), "9" * 30],
)
def test_other_amounts_rejected(amount):
    with pytest.raises(ValidationError):
        TopUpCreate.model_validate_json(f'{{"amount": {amount}}}')


def test_transfer_to_the_same_wallet_rejected():
    wallet_id = uuid.uuid4()

    with pytest.raises(ValidationError, match="same wallet"):
        TransferCreate(from_wallet_id=wallet_id, to_wallet_id=wallet_id, amount=1)

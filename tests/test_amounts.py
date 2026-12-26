import pytest
from pydantic import ValidationError

from app.schemas import MAX_AMOUNT, TopUpCreate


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

import pytest

from app.services.idempotency import hash_request


def test_hash_ignores_field_order():
    first = hash_request("POST", "/transfers", {"amount": 1, "to": "x"})
    second = hash_request("POST", "/transfers", {"to": "x", "amount": 1})

    assert first == second
    assert len(first) == 64


@pytest.mark.parametrize(
    "other",
    [
        ("PUT", "/transfers", {"amount": 1}),
        ("POST", "/wallets", {"amount": 1}),
        ("POST", "/transfers", {"amount": 2}),
        ("POST", "/transfers", {"amount": "1"}),
        ("POST", "/transfers", {"amount": 1, "note": None}),
    ],
)
def test_hash_changes_with_method_path_and_body(other):
    assert hash_request(*other) != hash_request("POST", "/transfers", {"amount": 1})

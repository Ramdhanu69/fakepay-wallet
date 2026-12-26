import pytest
from helpers import assert_invariants, create_wallet, get_balance, send, top_up


@pytest.fixture
def wallets(client, alice, bob):
    """Alice's wallet with 1000 paise and Bob's empty one."""
    source, target = create_wallet(client, alice), create_wallet(client, bob)
    top_up(client, alice, source, 1000)
    return source, target


def test_transfer_moves_money(client, alice, bob, session, wallets):
    source, target = wallets

    response = send(client, alice, source, target, 300)

    assert response.status_code == 201
    body = response.json()
    assert (body["from_wallet_id"], body["to_wallet_id"]) == (source, target)
    assert (body["amount"], body["balance"]) == (300, 700)
    assert get_balance(client, alice, source) == 700
    assert get_balance(client, bob, target) == 300
    assert_invariants(session)

import pytest
from helpers import create_wallet, send, top_up


def get_entries(client, headers, wallet_id, **params):
    return client.get(f"/wallets/{wallet_id}/entries", params=params, headers=headers)


def test_history_is_newest_first(client, alice, bob):
    mine, other = create_wallet(client, alice), create_wallet(client, bob)
    topped_up = top_up(client, alice, mine, 1000).json()
    sent = send(client, alice, mine, other, 300).json()
    received = send(client, bob, other, mine, 100).json()

    entries = get_entries(client, alice, mine).json()

    fields = ("transfer_id", "counterparty_wallet_id", "delta", "balance_after")
    assert [tuple(entry[field] for field in fields) for entry in entries] == [
        (received["id"], other, 100, 800),
        (sent["id"], other, -300, 700),
        (topped_up["id"], None, 1000, 1000),
    ]


def test_pages_have_no_gaps_or_repeats(client, alice):
    wallet_id = create_wallet(client, alice)
    for amount in range(1, 6):
        top_up(client, alice, wallet_id, amount)

    first = get_entries(client, alice, wallet_id, limit=2).json()
    top_up(client, alice, wallet_id, 99)  # a new entry must not shift the next page
    second = get_entries(client, alice, wallet_id, limit=2, before=first[-1]["id"]).json()
    third = get_entries(client, alice, wallet_id, limit=2, before=second[-1]["id"]).json()
    end = get_entries(client, alice, wallet_id, limit=2, before=third[-1]["id"]).json()

    assert [entry["delta"] for entry in first + second + third] == [5, 4, 3, 2, 1]
    assert end == []


@pytest.mark.parametrize(
    "params", [{"limit": 0}, {"limit": 101}, {"limit": "x"}, {"before": 0}, {"before": 2**63}]
)
def test_out_of_range_page_rejected(client, alice, params):
    wallet_id = create_wallet(client, alice)

    assert get_entries(client, alice, wallet_id, **params).status_code == 422

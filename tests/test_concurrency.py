from collections import Counter

from helpers import (
    assert_invariants,
    create_wallet,
    get_balance,
    run_parallel,
    send,
    top_up,
)


def test_live_server_answers_parallel_requests(live_client):
    responses = run_parallel([lambda: live_client.get("/health")] * 20)

    assert [response.status_code for response in responses] == [200] * 20


def test_double_spend(live_client, alice, bob, session):
    source, target = create_wallet(live_client, alice), create_wallet(live_client, bob)
    top_up(live_client, alice, source, 1000)

    responses = run_parallel([lambda: send(live_client, alice, source, target, 1000)] * 10)

    assert Counter(response.status_code for response in responses) == {201: 1, 409: 9}
    assert get_balance(live_client, alice, source) == 0
    assert get_balance(live_client, bob, target) == 1000
    assert_invariants(session)


def test_parallel_sends_stop_at_zero(live_client, alice, bob, session):
    source, target = create_wallet(live_client, alice), create_wallet(live_client, bob)
    top_up(live_client, alice, source, 1000)

    responses = run_parallel([lambda: send(live_client, alice, source, target, 100)] * 20)

    assert Counter(response.status_code for response in responses) == {201: 10, 409: 10}
    assert get_balance(live_client, alice, source) == 0
    assert get_balance(live_client, bob, target) == 1000
    assert_invariants(session)


def test_opposite_transfers_do_not_deadlock(live_client, alice, bob, session):
    one, two = create_wallet(live_client, alice), create_wallet(live_client, bob)
    top_up(live_client, alice, one, 1000)
    top_up(live_client, bob, two, 1000)

    responses = run_parallel(
        [
            lambda: send(live_client, alice, one, two, 10),
            lambda: send(live_client, bob, two, one, 10),
        ]
        * 25
    )

    assert Counter(response.status_code for response in responses) == {201: 50}
    assert get_balance(live_client, alice, one) == 1000
    assert get_balance(live_client, bob, two) == 1000
    assert_invariants(session)


def test_parallel_requests_with_one_key_move_money_once(live_client, alice, bob, session):
    source, target = create_wallet(live_client, alice), create_wallet(live_client, bob)
    top_up(live_client, alice, source, 1000)

    responses = run_parallel(
        [lambda: send(live_client, alice, source, target, 100, "key-00000001")] * 20
    )

    assert Counter(response.status_code for response in responses) == {201: 20}
    assert len({response.json()["id"] for response in responses}) == 1
    assert sum("Idempotent-Replayed" in response.headers for response in responses) == 19
    assert get_balance(live_client, alice, source) == 900
    assert get_balance(live_client, bob, target) == 100
    assert_invariants(session)


def test_parallel_top_ups_with_one_key_add_money_once(live_client, alice, session):
    wallet_id = create_wallet(live_client, alice)

    responses = run_parallel(
        [lambda: top_up(live_client, alice, wallet_id, 100, "key-00000001")] * 20
    )

    assert Counter(response.status_code for response in responses) == {201: 20}
    assert len({response.json()["id"] for response in responses}) == 1
    assert get_balance(live_client, alice, wallet_id) == 100
    assert_invariants(session)


def test_parallel_top_ups_with_different_keys_all_count(live_client, alice, session):
    wallet_id = create_wallet(live_client, alice)

    responses = run_parallel([lambda: top_up(live_client, alice, wallet_id, 100)] * 20)

    assert Counter(response.status_code for response in responses) == {201: 20}
    assert get_balance(live_client, alice, wallet_id) == 2000
    assert_invariants(session)

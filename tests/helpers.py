import threading
import uuid
from concurrent.futures import ThreadPoolExecutor

from sqlalchemy import func, select

from app.models import LedgerEntry, Transfer, Wallet


def create_wallet(client, headers, name="main") -> str:
    """Create a wallet and return its id."""
    response = client.post("/wallets", json={"name": name}, headers=headers)
    assert response.status_code == 201
    return response.json()["id"]


def with_key(headers, key=None) -> dict[str, str]:
    """Add an Idempotency-Key, a new one unless given."""
    return headers | {"Idempotency-Key": key or str(uuid.uuid4())}


def top_up(client, headers, wallet_id, amount, key=None):
    url = f"/wallets/{wallet_id}/topup"
    return client.post(url, json={"amount": amount}, headers=with_key(headers, key))


def get_balance(client, headers, wallet_id) -> int:
    return client.get(f"/wallets/{wallet_id}", headers=headers).json()["balance"]


def assert_invariants(session) -> None:
    """Check that no money appeared, disappeared or went below zero."""
    balances = dict(session.execute(select(Wallet.id, Wallet.balance)).all())
    deltas = dict(
        session.execute(
            select(LedgerEntry.wallet_id, func.sum(LedgerEntry.delta)).group_by(
                LedgerEntry.wallet_id
            )
        ).all()
    )
    topped_up = session.scalar(
        select(func.coalesce(func.sum(Transfer.amount), 0)).where(Transfer.from_wallet_id.is_(None))
    )
    assert balances == {wallet_id: deltas.get(wallet_id, 0) for wallet_id in balances}
    assert sum(balances.values()) == topped_up
    assert all(balance >= 0 for balance in balances.values())


def send(client, headers, source_id, target_id, amount, key=None):
    body = {"from_wallet_id": source_id, "to_wallet_id": target_id, "amount": amount}
    return client.post("/transfers", json=body, headers=with_key(headers, key))


def run_parallel(calls) -> list:
    """Run every call in its own thread, released at the same moment, and return the results."""
    barrier = threading.Barrier(len(calls))

    def run(call):
        barrier.wait()
        return call()

    with ThreadPoolExecutor(len(calls)) as pool:
        return list(pool.map(run, calls))

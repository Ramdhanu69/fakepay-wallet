# fakepay-wallet

Fake-money wallet API. Runs locally, test data only.

## Setup and run

Needs Python 3.12+ and Docker with Compose. Commands are for PowerShell.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
Copy-Item .env.example .env
```

Fill in `.env`: one database password, the same in all three places, and a `JWT_SECRET`. Then:

```powershell
docker compose up -d --wait
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:create_app --factory --host 127.0.0.1
```

Open http://127.0.0.1:8000/docs. Register, press **Authorize** and log in with your email as the
username, then try the routes. `POST /transfers` and `POST /wallets/{id}/topup` need an
`Idempotency-Key` header: any new text of 8 to 128 characters for each new payment, and the same
text again when you retry one.

Amounts are whole paise (`100` is one rupee), from 1 to 1,000,000 per request.

Tests use the separate `wallet_test` database and empty it before each test:

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check
```

## Design: locking and idempotency

A transfer is one database transaction (READ COMMITTED):

1. **Claim the key.** Insert `(user_id, key)` with `ON CONFLICT DO NOTHING`. A second request with
   the same key waits here until the first one commits or rolls back.
2. **Already used?** Return the stored status and body with `Idempotent-Replayed: true`. If the
   stored request hash (method, path, body) differs, return 422.
3. **Lock both wallets** with `SELECT ... FOR UPDATE`, then check the owner and the balance.
4. **Move the money**: update both balances, insert the transfer and two ledger entries, store the
   response under the key, commit.

Why it is built this way:

- **The lock comes before the balance check.** Otherwise parallel requests all read the same
  balance, all pass the check, and the money is spent more than once.
- **Wallets are locked in id order.** Two opposite transfers then queue up instead of each holding
  the wallet the other one needs.
- **The key and the money share a transaction.** There is no moment where money has moved but the
  key is unused, or the other way round.
- **"Insufficient funds" is stored, "not found" is not.** Retrying a refused payment gives the same
  409 even after a top-up; a new attempt needs a new key. A 404 rolls back and leaves the key free.
- **Keys belong to a user**, so nobody can read a response by guessing someone else's key.
- **A wallet that is not yours looks like one that does not exist**: the same 404.

Top-ups follow the same steps with one wallet. Every change to a balance has a ledger entry, and the
tests check that each balance equals the sum of its entries, that all balances together equal all
top-ups, and that none is negative. The database also refuses a negative balance on its own.

## Known gaps

- No rate limit, on login or anywhere else.
- No token revocation: a token works until it expires after 30 minutes, and there is no logout.
- Registering shows whether an email already has an account (409), and emails are not verified.
- Idempotency keys are kept forever.

## How I broke it and fixed it

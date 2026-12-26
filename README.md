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

## Known gaps

## How I broke it and fixed it

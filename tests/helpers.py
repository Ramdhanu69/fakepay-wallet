def create_wallet(client, headers, name="main") -> str:
    """Create a wallet and return its id."""
    response = client.post("/wallets", json={"name": name}, headers=headers)
    assert response.status_code == 201
    return response.json()["id"]


def top_up(client, headers, wallet_id, amount):
    return client.post(f"/wallets/{wallet_id}/topup", json={"amount": amount}, headers=headers)


def get_balance(client, headers, wallet_id) -> int:
    return client.get(f"/wallets/{wallet_id}", headers=headers).json()["balance"]

def create_wallet(client, headers, name="main") -> str:
    """Create a wallet and return its id."""
    response = client.post("/wallets", json={"name": name}, headers=headers)
    assert response.status_code == 201
    return response.json()["id"]

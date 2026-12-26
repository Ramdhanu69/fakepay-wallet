import json
from hashlib import sha256


def hash_request(method: str, path: str, body: dict) -> str:
    """Identify a request by its content; the order of the body's fields does not matter."""
    return sha256(json.dumps([method, path, body], sort_keys=True).encode()).hexdigest()

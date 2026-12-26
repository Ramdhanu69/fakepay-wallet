from pwdlib import PasswordHash

password_hasher = PasswordHash.recommended()  # Argon2id


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return password_hasher.verify(password, password_hash)

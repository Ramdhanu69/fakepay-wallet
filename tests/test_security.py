from app.security import hash_password, verify_password


def test_password_hash_verifies_only_the_right_password():
    password_hash = hash_password("correct horse")

    assert verify_password("correct horse", password_hash)
    assert not verify_password("wrong horse", password_hash)


def test_password_hash_is_salted_argon2id():
    first, second = hash_password("correct horse"), hash_password("correct horse")

    assert first.startswith("$argon2id$")
    assert first != second


from app.core.security import hash_password, verify_password


def test_password_is_hashed():
    password = "HelixTest@123"

    hashed_password = hash_password(password)

    assert hashed_password != password
    assert hashed_password.startswith("$argon2id$")


def test_correct_password_verification():
    password = "HelixTest@123"
    hashed_password = hash_password(password)

    assert verify_password(password, hashed_password) is True


def test_incorrect_password_verification():
    hashed_password = hash_password("HelixTest@123")

    assert verify_password("WrongPassword@123", hashed_password) is False


def test_same_password_generates_different_hashes():
    password = "HelixTest@123"

    first_hash = hash_password(password)
    second_hash = hash_password(password)

    assert first_hash != second_hash
    assert verify_password(password, first_hash) is True
    assert verify_password(password, second_hash) is True

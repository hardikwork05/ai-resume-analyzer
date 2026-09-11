"""Password hashing must work. Registration was broken for every user because
passlib's bcrypt version probe failed and reported it as a length error."""

import pytest

from app.core.security import (
    MAX_PASSWORD_BYTES,
    PasswordTooLongError,
    hash_password,
    verify_password,
)


def test_ordinary_password_round_trips():
    hashed = hash_password("demo12345")
    assert hashed.startswith("$2b$")
    assert verify_password("demo12345", hashed)
    assert not verify_password("wrong-password", hashed)


def test_hash_is_salted():
    assert hash_password("same-password") != hash_password("same-password")


def test_password_at_the_limit_is_accepted():
    hashed = hash_password("a" * MAX_PASSWORD_BYTES)
    assert verify_password("a" * MAX_PASSWORD_BYTES, hashed)


def test_password_over_the_limit_is_rejected_not_truncated():
    # bcrypt ignores bytes past 72; truncating would make these equivalent.
    with pytest.raises(PasswordTooLongError):
        hash_password("a" * (MAX_PASSWORD_BYTES + 1))


def test_multibyte_password_is_measured_in_bytes():
    # "é" is two bytes, so 40 of them exceed the limit even though len() is 40.
    with pytest.raises(PasswordTooLongError):
        hash_password("é" * 40)


def test_verify_against_a_non_bcrypt_value_is_false_not_an_error():
    assert not verify_password("anything", "not-a-hash")

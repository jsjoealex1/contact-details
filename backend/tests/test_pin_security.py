"""Unit tests for PIN hashing and verification (Argon2id)."""
import pytest

from app.core.security import hash_pin, verify_pin, validate_pin


def test_validate_pin_accepts_four_digits():
    assert validate_pin("1234") is True
    assert validate_pin("0000") is True


def test_validate_pin_rejects_non_four():
    assert validate_pin("123") is False
    assert validate_pin("12345") is False
    assert validate_pin("12ab") is False
    assert validate_pin("") is False


def test_hash_pin_different_each_time():
    h1 = hash_pin("1234")
    h2 = hash_pin("1234")
    assert h1 != h2  # salted


def test_verify_pin_success():
    h = hash_pin("1234")
    assert verify_pin(h, "1234") is True


def test_verify_pin_wrong_fails():
    h = hash_pin("1234")
    assert verify_pin(h, "0000") is False


def test_hash_pin_invalid_raises():
    with pytest.raises(ValueError, match="4 digits"):
        hash_pin("12")

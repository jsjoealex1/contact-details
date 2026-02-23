"""Unit tests for email and phone normalization."""
import pytest
from app.services.normalize import normalize_email, normalize_phone


def test_normalize_email_lowercase():
    assert normalize_email("  User@Example.COM  ") == "user@example.com"


def test_normalize_email_trim():
    assert normalize_email("  a@b.co  ") == "a@b.co"


def test_normalize_phone_e164_uk():
    assert normalize_phone("+44 7700 900000", "GB") == "+447700900000"


def test_normalize_phone_with_default_region():
    assert normalize_phone("07700900000", "GB") == "+447700900000"


def test_normalize_phone_invalid_raises():
    with pytest.raises(ValueError):
        normalize_phone("not-a-number", "GB")

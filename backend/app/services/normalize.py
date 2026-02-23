"""Email and phone normalization. Uses DEFAULT_COUNTRY for phone."""
from __future__ import annotations

import phonenumbers
from phonenumbers import NumberParseException
from phonenumbers.phonenumberutil import NumberParseException as UtilException

from app.core.config import get_settings


def normalize_email(raw: str) -> str:
    return raw.strip().lower()


def normalize_phone(raw: str, default_region: str | None = None) -> str:
    """
    Parse and return E.164 string. Uses default_region if no country code in raw.
    Raises ValueError if invalid.
    """
    region = default_region or get_settings().default_country
    try:
        parsed = phonenumbers.parse(raw, region)
    except (NumberParseException, UtilException) as e:
        raise ValueError(f"Invalid phone number: {e}") from e
    if not phonenumbers.is_valid_number(parsed):
        raise ValueError("Phone number is not valid")
    return phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)

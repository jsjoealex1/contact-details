"""PIN hashing and verification with Argon2id. Never log PIN or hash."""
import re

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

PIN_PATTERN = re.compile(r"^\d{4}$")
_hasher = PasswordHasher(time_cost=2, memory_cost=65536)


def validate_pin(pin: str) -> bool:
    return bool(PIN_PATTERN.match(pin))


def hash_pin(pin: str) -> str:
    if not validate_pin(pin):
        raise ValueError("PIN must be exactly 4 digits")
    return _hasher.hash(pin)


def verify_pin(pin_hash: str, pin: str) -> bool:
    if not validate_pin(pin):
        return False
    try:
        _hasher.verify(pin_hash, pin)
        return True
    except VerifyMismatchError:
        return False

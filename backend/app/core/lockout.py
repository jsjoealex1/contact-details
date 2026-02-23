"""In-memory lockout: 5 failed PIN attempts -> 15 min lock. Abstract for Redis later."""
from __future__ import annotations

import time
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from sqlalchemy.orm import Session

LOCKOUT_THRESHOLD = 5
LOCKOUT_DURATION_SECONDS = 15 * 60  # 15 minutes

# Key: (email_normalized, phone_e164) -> { "fail_count": int, "locked_until": float | None }
_lockout_store: dict[tuple[str, str], dict] = {}


def _key(email: str, phone: str) -> tuple[str, str]:
    return (email, phone)


def record_failure(email_normalized: str, phone_e164: str) -> int:
    """Record a failed attempt. Returns new fail count."""
    k = _key(email_normalized, phone_e164)
    entry = _lockout_store.get(k)
    if not entry:
        entry = {"fail_count": 0, "locked_until": None}
        _lockout_store[k] = entry
    entry["fail_count"] = entry["fail_count"] + 1
    if entry["fail_count"] >= LOCKOUT_THRESHOLD:
        entry["locked_until"] = time.monotonic() + LOCKOUT_DURATION_SECONDS
    return entry["fail_count"]


def is_locked(email_normalized: str, phone_e164: str) -> tuple[bool, float]:
    """
    Returns (locked, retry_after_seconds).
    retry_after_seconds is 0 if not locked.
    """
    k = _key(email_normalized, phone_e164)
    entry = _lockout_store.get(k)
    if not entry or not entry.get("locked_until"):
        return False, 0.0
    until = entry["locked_until"]
    if time.monotonic() >= until:
        entry["locked_until"] = None
        entry["fail_count"] = 0
        return False, 0.0
    return True, until - time.monotonic()


def reset_on_success(email_normalized: str, phone_e164: str) -> None:
    k = _key(email_normalized, phone_e164)
    if k in _lockout_store:
        _lockout_store[k] = {"fail_count": 0, "locked_until": None}

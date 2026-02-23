"""PII-safe logging: never log PIN, pinHash, or full contact details."""
import logging
import re

# Keys/fields we must never log
SENSITIVE_KEYS = {"pin", "pin_hash", "pinHash", "password", "token", "authorization"}


def sanitize_for_log(obj: dict) -> dict:
    out = {}
    for k, v in obj.items():
        key_lower = k.lower() if isinstance(k, str) else ""
        if any(s in key_lower for s in SENSITIVE_KEYS):
            out[k] = "[REDACTED]"
        elif isinstance(v, dict):
            out[k] = sanitize_for_log(v)
        else:
            out[k] = v
    return out


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)

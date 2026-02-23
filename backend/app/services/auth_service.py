"""Auth: PIN verify, lockout, signed user token. Admin token check."""
from __future__ import annotations

import hmac
import hashlib
import json
import time
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import verify_pin
from app.core.lockout import is_locked, record_failure, reset_on_success
from app.db.models import Person
from app.services.normalize import normalize_email, normalize_phone

TOKEN_TTL_SECONDS = 86400  # 24h
RESET_TOKEN_TTL_SECONDS = 15 * 60  # 15 min


def _sign_payload(payload: dict) -> str:
    key = get_settings().secret_key.encode()
    msg = json.dumps(payload, sort_keys=True).encode()
    sig = hmac.new(key, msg, hashlib.sha256).hexdigest()
    return f"{payload['person_id']}.{payload['exp']}.{sig}"


def _verify_token(token: str) -> UUID | None:
    try:
        parts = token.split(".")
        if len(parts) != 3:
            return None
        person_id_s, exp_s, _ = parts
        person_id = UUID(person_id_s)
        exp = int(exp_s)
        if time.time() > exp:
            return None
        expected = _sign_payload({"person_id": person_id_s, "exp": exp_s})
        if not hmac.compare_digest(token, expected):
            return None
        return person_id
    except (ValueError, TypeError):
        return None


def issue_token(person_id: UUID) -> str:
    exp = int(time.time()) + TOKEN_TTL_SECONDS
    payload = {"person_id": str(person_id), "exp": str(exp)}
    return _sign_payload(payload)


def verify_user_token(token: str) -> UUID | None:
    return _verify_token(token)


def authenticate(
    db: Session, email: str, phone: str, pin: str
) -> tuple[Person | None, str]:
    """
    Returns (person, error_code). error_code is "" on success.
    Possible codes: "locked", "not_found", "invalid_pin"
    """
    email_norm = normalize_email(email)
    try:
        phone_e164 = normalize_phone(phone)
    except ValueError:
        return None, "not_found"
    locked, retry_after = is_locked(email_norm, phone_e164)
    if locked:
        return None, "locked"
    person = (
        db.execute(
            select(Person).where(
                Person.email_normalized == email_norm,
                Person.phone_e164 == phone_e164,
            )
        )
    ).scalars().one_or_none()
    if not person:
        return None, "not_found"
    if not verify_pin(person.pin_hash, pin):
        record_failure(email_norm, phone_e164)
        return None, "invalid_pin"
    reset_on_success(email_norm, phone_e164)
    return person, ""


def require_admin_token(authorization: str | None) -> bool:
    if not authorization or not authorization.startswith("Bearer "):
        return False
    token = authorization[7:].strip()
    return token and token == get_settings().admin_token


def issue_reset_token(person_id: UUID) -> tuple[str, int]:
    exp = int(time.time()) + RESET_TOKEN_TTL_SECONDS
    payload = {"person_id": str(person_id), "exp": str(exp), "scope": "reset_pin"}
    # Use a different shape so user tokens can't be used as reset tokens
    key = get_settings().secret_key.encode()
    msg = json.dumps(payload, sort_keys=True).encode()
    sig = hmac.new(key, msg, hashlib.sha256).hexdigest()
    token = f"reset.{person_id}.{exp}.{sig}"
    return token, RESET_TOKEN_TTL_SECONDS


def verify_reset_token(token: str) -> UUID | None:
    try:
        if not token.startswith("reset."):
            return None
        parts = token.split(".")
        if len(parts) != 4:
            return None
        _, person_id_s, exp_s, sig = parts
        person_id = UUID(person_id_s)
        exp = int(exp_s)
        if time.time() > exp:
            return None
        payload = {"person_id": person_id_s, "exp": exp_s, "scope": "reset_pin"}
        key = get_settings().secret_key.encode()
        msg = json.dumps(payload, sort_keys=True).encode()
        expected_sig = hmac.new(key, msg, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, expected_sig):
            return None
        return person_id
    except (ValueError, TypeError):
        return None


class AuthService:
    issue_token = staticmethod(issue_token)
    verify_user_token = staticmethod(verify_user_token)
    authenticate = staticmethod(authenticate)
    require_admin_token = staticmethod(require_admin_token)
    issue_reset_token = staticmethod(issue_reset_token)
    verify_reset_token = staticmethod(verify_reset_token)


auth_service = AuthService()

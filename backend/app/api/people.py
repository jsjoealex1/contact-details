"""People API: find-or-create, auth, update, change PIN."""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.people import (
    FindOrCreateIn,
    FindOrCreateOut,
    AuthIn,
    AuthOut,
    PersonOut,
    PersonUpdateIn,
    ChangePinIn,
    RedeemResetPinIn,
)
from app.services.people_service import people_service
from app.services.auth_service import (
    authenticate,
    issue_token,
    verify_user_token,
    verify_reset_token,
)
from app.services.audit_service import log_audit
from app.services.normalize import normalize_email, normalize_phone
from app.core.lockout import is_locked, record_failure, LOCKOUT_DURATION_SECONDS
from app.core.security import hash_pin, verify_pin

router = APIRouter(prefix="/api/people", tags=["people"])


def get_current_person_id(
    authorization: str | None = Header(None),
    db: Session = Depends(get_db),
) -> UUID:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid authorization")
    token = authorization[7:].strip()
    person_id = verify_user_token(token)
    if not person_id:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return person_id


@router.post("/find-or-create", response_model=FindOrCreateOut)
def find_or_create(
    payload: FindOrCreateIn,
    db: Session = Depends(get_db),
) -> FindOrCreateOut:
    try:
        person, created = people_service.find_or_create(db, payload)
    except ValueError as e:
        if "phone" in str(e).lower():
            raise HTTPException(status_code=400, detail=str(e)) from e
        raise HTTPException(status_code=400, detail=str(e)) from e
    except Exception as e:
        if "UniqueConstraint" in type(e).__name__ or "uq_people" in str(e):
            raise HTTPException(
                status_code=409,
                detail="A record with this email and phone already exists",
            ) from e
        raise
    if created:
        log_audit(db, "system", "CREATE_PERSON", person.person_id, {"created": True})
        return FindOrCreateOut(
            person_id=person.person_id,
            created=True,
            message="Saved successfully; use email + phone + PIN to edit.",
        )
    return FindOrCreateOut(
        person_id=person.person_id,
        created=False,
        message="Record found; you can edit after authentication.",
    )


@router.post("/auth", response_model=AuthOut)
def auth(
    payload: AuthIn,
    db: Session = Depends(get_db),
) -> AuthOut:
    email_norm = normalize_email(payload.email)
    try:
        phone_e164 = normalize_phone(payload.phone)
    except ValueError:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    locked, retry_after = is_locked(email_norm, phone_e164)
    if locked:
        log_audit(
            db,
            f"{email_norm}:{phone_e164}",
            "LOCKOUT",
            None,
            {"retry_after_seconds": int(retry_after)},
        )
        raise HTTPException(
            status_code=423,
            detail="Too many failed attempts. Try again later.",
            headers={"Retry-After": str(int(retry_after))},
        )
    person, err = authenticate(db, payload.email, payload.phone, payload.pin)
    if err == "not_found":
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if err == "invalid_pin":
        fail_count = record_failure(email_norm, phone_e164)
        log_audit(
            db,
            f"{email_norm}:{phone_e164}",
            "AUTH_FAIL",
            None,
            {"attempt": fail_count},
        )
        if fail_count >= 5:
            log_audit(
                db,
                f"{email_norm}:{phone_e164}",
                "LOCKOUT",
                None,
                {"retry_after_seconds": LOCKOUT_DURATION_SECONDS},
            )
            raise HTTPException(
                status_code=423,
                detail="Too many failed attempts. Try again later.",
                headers={"Retry-After": str(LOCKOUT_DURATION_SECONDS)},
            )
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = issue_token(person.person_id)
    return AuthOut(status="ok", person_id=person.person_id, token=token)


@router.post("/redeem-reset-pin")
def redeem_reset_pin(
    payload: RedeemResetPinIn,
    db: Session = Depends(get_db),
) -> dict:
    """Redeem admin-issued reset token to set a new PIN (no auth required)."""
    person_id = verify_reset_token(payload.reset_token)
    if not person_id:
        raise HTTPException(status_code=400, detail="Invalid or expired reset token")
    person = people_service.get_by_id(db, person_id)
    if not person:
        raise HTTPException(status_code=404, detail="Person not found")
    person.pin_hash = hash_pin(payload.new_pin)
    db.commit()
    log_audit(db, "reset_token", "PIN_CHANGE", person_id, {"via": "reset_token"})
    return {"status": "ok", "message": "PIN updated. You can sign in with your new PIN."}


def require_same_person(person_id: UUID, current_id: UUID) -> None:
    if person_id != current_id:
        raise HTTPException(status_code=403, detail="Forbidden")


@router.get("/{person_id}", response_model=PersonOut)
def get_person(
    person_id: UUID,
    current_id: UUID = Depends(get_current_person_id),
    db: Session = Depends(get_db),
) -> PersonOut:
    require_same_person(person_id, current_id)
    person = people_service.get_by_id(db, person_id)
    if not person:
        raise HTTPException(status_code=404, detail="Not found")
    return PersonOut.model_validate(person)


@router.put("/{person_id}", response_model=PersonOut)
def update_person(
    person_id: UUID,
    payload: PersonUpdateIn,
    current_id: UUID = Depends(get_current_person_id),
    db: Session = Depends(get_db),
) -> PersonOut:
    require_same_person(person_id, current_id)
    try:
        person = people_service.update(db, person_id, payload, updated_by=str(current_id))
    except ValueError as e:
        if "Duplicate" in str(e):
            raise HTTPException(status_code=409, detail=str(e)) from e
        raise HTTPException(status_code=400, detail=str(e)) from e
    if not person:
        raise HTTPException(status_code=404, detail="Not found")
    log_audit(db, str(current_id), "UPDATE_PERSON", person_id, {})
    return PersonOut.model_validate(person)


@router.post("/{person_id}/pin")
def change_pin(
    person_id: UUID,
    payload: ChangePinIn,
    current_id: UUID = Depends(get_current_person_id),
    db: Session = Depends(get_db),
) -> dict:
    require_same_person(person_id, current_id)
    person = people_service.get_by_id(db, person_id)
    if not person:
        raise HTTPException(status_code=404, detail="Not found")
    if not verify_pin(person.pin_hash, payload.old_pin):
        raise HTTPException(status_code=401, detail="Invalid PIN")
    person.pin_hash = hash_pin(payload.new_pin)
    db.commit()
    log_audit(db, str(current_id), "PIN_CHANGE", person_id, {})
    return {"status": "ok"}
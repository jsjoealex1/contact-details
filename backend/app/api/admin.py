"""Admin API: CSV export, reset PIN. Requires Authorization: Bearer <ADMIN_TOKEN>."""
import csv
import io
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Header
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.db.models import Person
from app.schemas.admin import ResetPinOut
from app.services.auth_service import require_admin_token, issue_reset_token
from app.services.audit_service import log_audit

router = APIRouter(prefix="/api/admin", tags=["admin"])


def require_admin(authorization: str | None = Header(None)) -> None:
    if not require_admin_token(authorization):
        raise HTTPException(status_code=401, detail="Admin authentication required")


@router.get("/people/export.csv")
def export_csv(
    _: None = Depends(require_admin),
    db: Session = Depends(get_db),
) -> StreamingResponse:
    """Stream CSV of all contacts. Excludes pin_hash. No PIN in output."""
    rows = list(db.execute(select(Person)).scalars().all())

    def generate():
        out = io.StringIO()
        writer = csv.writer(out)
        headers = [
            "person_id",
            "first_name",
            "last_name",
            "email_raw",
            "phone_raw",
            "street1",
            "street2",
            "city",
            "region",
            "postal_code",
            "country",
            "created_at",
            "updated_at",
        ]
        writer.writerow(headers)
        yield out.getvalue()
        for person in rows:
            out = io.StringIO()
            writer = csv.writer(out)
            writer.writerow(
                [
                    str(person.person_id),
                    person.first_name,
                    person.last_name,
                    person.email_raw,
                    person.phone_raw,
                    person.street1,
                    person.street2 or "",
                    person.city,
                    person.region,
                    person.postal_code,
                    person.country,
                    person.created_at.isoformat() if person.created_at else "",
                    person.updated_at.isoformat() if person.updated_at else "",
                ]
            )
            yield out.getvalue()

    log_audit(db, "admin", "EXPORT", None, {"rows": len(rows)})
    return StreamingResponse(
        generate(),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=people_export.csv"},
    )


@router.post("/people/{person_id}/reset-pin", response_model=ResetPinOut)
def reset_pin(
    person_id: UUID,
    _: None = Depends(require_admin),
    db: Session = Depends(get_db),
) -> ResetPinOut:
    person = db.get(Person, person_id)
    if not person:
        raise HTTPException(status_code=404, detail="Person not found")
    token, expires_in = issue_reset_token(person_id)
    log_audit(
        db,
        "admin",
        "PIN_RESET_REQUEST",
        person_id,
        {"expires_in_seconds": expires_in},
    )
    return ResetPinOut(
        person_id=person_id,
        reset_token=token,
        expires_in_seconds=expires_in,
    )

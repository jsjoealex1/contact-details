"""Append-only audit logging."""
from __future__ import annotations

from uuid import UUID

from sqlalchemy.orm import Session

from app.db.models import AuditEvent


def log_audit(
    db: Session,
    actor: str,
    action: str,
    person_id: UUID | None = None,
    meta: dict | None = None,
) -> None:
    event = AuditEvent(actor=actor, action=action, person_id=person_id, meta=meta or {})
    db.add(event)
    db.commit()

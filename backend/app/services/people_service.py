"""People CRUD and find-or-create. Normalizes email/phone on every write."""
from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.models import Person
from app.schemas.people import AddressIn, FindOrCreateIn, PersonUpdateIn
from app.services.normalize import normalize_email, normalize_phone
from app.core.security import hash_pin


class PeopleService:
    def find_or_create(self, db: Session, payload: FindOrCreateIn) -> tuple[Person, bool]:
        """
        Normalize email/phone. If (email_normalized, phone_e164) exists return (person, False).
        Else create and return (person, True). Raises ValueError for invalid phone.
        """
        email_norm = normalize_email(payload.email)
        phone_e164 = normalize_phone(payload.phone)
        existing = (
            db.execute(
                select(Person).where(
                    Person.email_normalized == email_norm,
                    Person.phone_e164 == phone_e164,
                )
            )
        ).scalars().one_or_none()
        if existing:
            return existing, False
        pin_hash = hash_pin(payload.pin)
        addr = payload.address
        person = Person(
            first_name=payload.first_name,
            last_name=payload.last_name,
            email_raw=payload.email,
            email_normalized=email_norm,
            phone_raw=payload.phone,
            phone_e164=phone_e164,
            street1=addr.street1,
            street2=addr.street2,
            city=addr.city,
            region=addr.region,
            postal_code=addr.postal_code,
            country=addr.country,
            pin_hash=pin_hash,
        )
        db.add(person)
        try:
            db.commit()
            db.refresh(person)
        except IntegrityError:
            db.rollback()
            existing = (
                db.execute(
                    select(Person).where(
                        Person.email_normalized == email_norm,
                        Person.phone_e164 == phone_e164,
                    )
                )
            ).scalars().one_or_none()
            if existing:
                return existing, False
            raise
        return person, True

    def get_by_id(self, db: Session, person_id: UUID) -> Person | None:
        return db.get(Person, person_id)

    def update(
        self,
        db: Session,
        person_id: UUID,
        payload: PersonUpdateIn,
        updated_by: str | None = None,
    ) -> Person | None:
        person = db.get(Person, person_id)
        if not person:
            return None
        data = payload.model_dump(exclude_unset=True)
        if payload.email is not None:
            email_norm = normalize_email(payload.email)
            person.email_raw = payload.email
            person.email_normalized = email_norm
            data.pop("email", None)
        if payload.phone is not None:
            phone_e164 = normalize_phone(payload.phone)
            person.phone_raw = payload.phone
            person.phone_e164 = phone_e164
            data.pop("phone", None)
        for k, v in data.items():
            if hasattr(person, k):
                setattr(person, k, v)
        # Re-check uniqueness if email/phone changed
        if payload.email is not None or payload.phone is not None:
            other = (
                db.execute(
                    select(Person).where(
                        Person.email_normalized == person.email_normalized,
                        Person.phone_e164 == person.phone_e164,
                        Person.person_id != person_id,
                    )
                )
            ).scalars().one_or_none()
            if other:
                raise ValueError("Duplicate email+phone")
        person.updated_by = updated_by
        try:
            db.commit()
            db.refresh(person)
        except IntegrityError:
            db.rollback()
            raise ValueError("Duplicate email+phone")
        return person


people_service = PeopleService()

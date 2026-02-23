"""Tests for composite uniqueness (email_normalized, phone_e164)."""
import pytest

from app.db.models import Person


def test_person_has_composite_unique_constraint():
    """Person table must have unique constraint on (email_normalized, phone_e164)."""
    table = Person.__table__
    uq = [c for c in table.constraints if c.name == "uq_people_email_phone"]
    assert len(uq) == 1
    assert "email_normalized" in [c.name for c in uq[0].columns]
    assert "phone_e164" in [c.name for c in uq[0].columns]


# Integration tests (find-or-create 201/200, duplicate 409) require a running Postgres.
# Run with: pytest -m integration (and set DATABASE_URL to Postgres).
# The schema uniqueness is verified by test_person_has_composite_unique_constraint above.

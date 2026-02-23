"""Admin API schemas."""
from uuid import UUID

from pydantic import BaseModel, Field


class ResetPinOut(BaseModel):
    person_id: UUID
    reset_token: str
    expires_in_seconds: int

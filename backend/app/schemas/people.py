"""Request/response schemas for people API."""
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field


class AddressIn(BaseModel):
    street1: str = Field(..., min_length=1, max_length=512)
    street2: str | None = Field(None, max_length=512)
    city: str = Field(..., min_length=1, max_length=255)
    region: str = Field(..., min_length=1, max_length=255)
    postal_code: str = Field(..., min_length=1, max_length=64)
    country: str = Field(..., min_length=2, max_length=2)


class FindOrCreateIn(BaseModel):
    first_name: str = Field(..., min_length=1, max_length=255)
    last_name: str = Field(..., min_length=1, max_length=255)
    email: EmailStr
    phone: str = Field(..., min_length=1, max_length=64)
    pin: str = Field(..., pattern=r"^\d{4}$")
    address: AddressIn


class AuthIn(BaseModel):
    email: EmailStr
    phone: str = Field(..., min_length=1, max_length=64)
    pin: str = Field(..., pattern=r"^\d{4}$")


class PersonUpdateIn(BaseModel):
    first_name: str | None = Field(None, min_length=1, max_length=255)
    last_name: str | None = Field(None, min_length=1, max_length=255)
    email: EmailStr | None = None
    phone: str | None = Field(None, min_length=1, max_length=64)
    street1: str | None = Field(None, min_length=1, max_length=512)
    street2: str | None = Field(None, max_length=512)
    city: str | None = Field(None, min_length=1, max_length=255)
    region: str | None = Field(None, min_length=1, max_length=255)
    postal_code: str | None = Field(None, min_length=1, max_length=64)
    country: str | None = Field(None, min_length=2, max_length=2)


class ChangePinIn(BaseModel):
    old_pin: str = Field(..., pattern=r"^\d{4}$")
    new_pin: str = Field(..., pattern=r"^\d{4}$")


class RedeemResetPinIn(BaseModel):
    reset_token: str
    new_pin: str = Field(..., pattern=r"^\d{4}$")


class PersonOut(BaseModel):
    person_id: UUID
    first_name: str
    last_name: str
    email_raw: str
    phone_raw: str
    street1: str
    street2: str | None
    city: str
    region: str
    postal_code: str
    country: str

    model_config = {"from_attributes": True}


class AuthOut(BaseModel):
    status: str = "ok"
    person_id: UUID
    token: str


class FindOrCreateOut(BaseModel):
    person_id: UUID
    created: bool
    message: str

import re
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

MOBILE_PATTERN = re.compile(r"^(?:[6-9]\d{9}|\+[1-9]\d{9,14})$")


def normalize_and_validate_mobile(value: str) -> str:
    """Strip formatting characters and validate Indian 10-digit or E.164 mobile numbers."""
    cleaned = re.sub(r"[\s\-()]+", "", value.strip())
    if not MOBILE_PATTERN.match(cleaned):
        raise ValueError(
            "Enter a valid 10-digit mobile number or international format (e.g., +919876543210)."
        )
    return cleaned


def validate_full_name(value: str) -> str:
    """Trim and validate citizen full name."""
    cleaned = " ".join(value.strip().split())
    if len(cleaned) < 2:
        raise ValueError("Full name must be at least 2 characters long.")
    if len(cleaned) > 150:
        raise ValueError("Full name must not exceed 150 characters.")
    return cleaned


class UserProfileResponse(BaseModel):
    """Basic citizen profile payload extensible for Module 2."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    preferred_language: str
    profile_completion_percentage: int
    created_at: datetime
    updated_at: datetime


class UserResponse(BaseModel):
    """Authenticated user account representation (never exposes password hash)."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    full_name: str
    email: EmailStr
    mobile_number: str
    role: str
    is_active: bool
    is_verified: bool
    created_at: datetime
    updated_at: datetime
    profile: UserProfileResponse | None = None


class UserBasicUpdateRequest(BaseModel):
    """Allowed basic profile updates for Module 1."""

    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    mobile_number: str | None = Field(default=None, min_length=10, max_length=20)
    preferred_language: str | None = Field(default=None, min_length=2, max_length=32)

    @field_validator("full_name")
    @classmethod
    def check_full_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return validate_full_name(value)

    @field_validator("mobile_number")
    @classmethod
    def check_mobile_number(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return normalize_and_validate_mobile(value)

    @field_validator("preferred_language")
    @classmethod
    def check_preferred_language(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip().lower()
        if not re.match(r"^[a-z]{2,10}(-[a-z]{2,10})?$", cleaned):
            raise ValueError("Preferred language must be a valid language code (e.g., en, hi).")
        return cleaned

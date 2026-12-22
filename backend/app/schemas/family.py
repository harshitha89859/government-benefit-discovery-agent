from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class FamilyRelationship(str, Enum):
    """Supported relationship categories for citizen family records."""

    FATHER = "father"
    MOTHER = "mother"
    SPOUSE = "spouse"
    SON = "son"
    DAUGHTER = "daughter"
    BROTHER = "brother"
    SISTER = "sister"
    OTHER = "other"


def calculate_age_from_dob(dob: date, today: date | None = None) -> int:
    """Compute completed years of age from a birth date."""
    ref = today or date.today()
    return ref.year - dob.year - ((ref.month, ref.day) < (dob.month, dob.day))


def validate_birth_date(dob: date) -> date:
    """Validate that a date of birth is not in the future and within realistic human bounds."""
    today = date.today()
    if dob > today:
        raise ValueError("Date of birth cannot be in the future.")
    if calculate_age_from_dob(dob, today) > 125:
        raise ValueError("Date of birth indicates an age exceeding 125 years.")
    return dob


def clean_optional_text(value: str | None, max_length: int) -> str | None:
    """Normalize blank strings to None and collapse internal whitespace."""
    if value is None:
        return None
    cleaned = " ".join(value.strip().split())
    if not cleaned:
        return None
    if len(cleaned) > max_length:
        raise ValueError(f"Value must not exceed {max_length} characters.")
    return cleaned


def validate_non_negative_decimal(value: Decimal | None, label: str) -> Decimal | None:
    """Ensure monetary amounts are non-negative when provided."""
    if value is None:
        return None
    if value < Decimal("0"):
        raise ValueError(f"{label} cannot be negative.")
    return value


class FamilyMemberBase(BaseModel):
    """Shared validation for family member create/update requests."""

    @staticmethod
    def validate_member_name(value: str) -> str:
        cleaned = " ".join(value.strip().split())
        if len(cleaned) < 2:
            raise ValueError("Family member name must be at least 2 characters long.")
        if len(cleaned) > 150:
            raise ValueError("Family member name must not exceed 150 characters.")
        return cleaned


class FamilyMemberCreateRequest(FamilyMemberBase):
    """Payload for adding a family member to the authenticated citizen's profile."""

    relationship: FamilyRelationship
    name: str = Field(..., min_length=2, max_length=150)
    date_of_birth: date | None = None
    age: int | None = Field(default=None, ge=0, le=125)
    occupation: str | None = Field(default=None, max_length=120)
    income: Decimal | None = None
    dependency_status: bool = False

    @field_validator("name")
    @classmethod
    def check_name(cls, value: str) -> str:
        return cls.validate_member_name(value)

    @field_validator("date_of_birth")
    @classmethod
    def check_dob(cls, value: date | None) -> date | None:
        if value is None:
            return None
        return validate_birth_date(value)

    @field_validator("occupation")
    @classmethod
    def check_occupation(cls, value: str | None) -> str | None:
        return clean_optional_text(value, 120)

    @field_validator("income")
    @classmethod
    def check_income(cls, value: Decimal | None) -> Decimal | None:
        return validate_non_negative_decimal(value, "Family member income")

    @model_validator(mode="after")
    def sync_age_and_dob(self) -> "FamilyMemberCreateRequest":
        if self.date_of_birth is not None:
            self.age = calculate_age_from_dob(self.date_of_birth)
        return self


class FamilyMemberUpdateRequest(FamilyMemberBase):
    """Payload for updating an existing family member record."""

    relationship: FamilyRelationship | None = None
    name: str | None = Field(default=None, min_length=2, max_length=150)
    date_of_birth: date | None = None
    age: int | None = Field(default=None, ge=0, le=125)
    occupation: str | None = Field(default=None, max_length=120)
    income: Decimal | None = None
    dependency_status: bool | None = None

    @field_validator("name")
    @classmethod
    def check_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return cls.validate_member_name(value)

    @field_validator("date_of_birth")
    @classmethod
    def check_dob(cls, value: date | None) -> date | None:
        if value is None:
            return None
        return validate_birth_date(value)

    @field_validator("occupation")
    @classmethod
    def check_occupation(cls, value: str | None) -> str | None:
        return clean_optional_text(value, 120)

    @field_validator("income")
    @classmethod
    def check_income(cls, value: Decimal | None) -> Decimal | None:
        return validate_non_negative_decimal(value, "Family member income")

    @model_validator(mode="after")
    def sync_age_and_dob(self) -> "FamilyMemberUpdateRequest":
        if self.date_of_birth is not None:
            self.age = calculate_age_from_dob(self.date_of_birth)
        return self


class FamilyMemberResponse(BaseModel):
    """Structured family member output."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    profile_id: UUID
    relationship: str
    name: str
    date_of_birth: date | None
    age: int | None
    occupation: str | None
    income: Decimal | None
    dependency_status: bool
    created_at: datetime
    updated_at: datetime


class FamilyListResponse(BaseModel):
    """Family summary including household-neutral income aggregation."""

    members: list[FamilyMemberResponse]
    member_count: int
    dependent_count: int
    declared_members_income_total: Decimal | None
    income_calculation_note: str

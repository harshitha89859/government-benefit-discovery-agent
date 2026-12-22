from datetime import date, datetime
from enum import Enum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class DocumentTypeEnum(str, Enum):
    AADHAAR_CARD = "aadhaar_card"
    INCOME_CERTIFICATE = "income_certificate"
    CASTE_CERTIFICATE = "caste_certificate"
    RESIDENCE_CERTIFICATE = "residence_certificate"
    RATION_CARD = "ration_card"
    BANK_PASSBOOK = "bank_passbook"
    PHOTOGRAPH = "photograph"
    EDUCATIONAL_CERTIFICATE = "educational_certificate"
    DISABILITY_CERTIFICATE = "disability_certificate"
    BIRTH_CERTIFICATE = "birth_certificate"
    LAND_OWNERSHIP_DOCUMENT = "land_ownership_document"
    OTHER = "other"


class DocumentStatusEnum(str, Enum):
    NOT_UPLOADED = "not_uploaded"
    UPLOADED = "uploaded"
    PENDING_VERIFICATION = "pending_verification"
    VERIFIED = "verified"
    REJECTED = "rejected"
    EXPIRED = "expired"
    NEEDS_REPLACEMENT = "needs_replacement"


def clean_optional_str(value: str | None, max_len: int) -> str | None:
    if value is None:
        return None
    cleaned = " ".join(value.strip().split())
    if not cleaned:
        return None
    if len(cleaned) > max_len:
        raise ValueError(f"Value must not exceed {max_len} characters.")
    return cleaned


class CitizenDocumentUpdateRequest(BaseModel):
    """Allowed metadata updates by the document owner (never allows setting status=verified)."""

    document_type: DocumentTypeEnum | None = None
    document_title: str | None = Field(default=None, min_length=2, max_length=200)
    issuing_authority: str | None = Field(default=None, max_length=200)
    issue_date: date | None = None
    expiry_date: date | None = None
    description: str | None = Field(default=None, max_length=1000)

    @field_validator("document_title")
    @classmethod
    def check_title(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = " ".join(value.strip().split())
        if len(cleaned) < 2:
            raise ValueError("Document title must be at least 2 characters.")
        return cleaned

    @field_validator("issuing_authority")
    @classmethod
    def check_authority(cls, value: str | None) -> str | None:
        return clean_optional_str(value, 200)

    @field_validator("description")
    @classmethod
    def check_description(cls, value: str | None) -> str | None:
        return clean_optional_str(value, 1000)

    @model_validator(mode="after")
    def validate_dates(self) -> "CitizenDocumentUpdateRequest":
        if self.issue_date and self.issue_date > date.today():
            raise ValueError("Issue date cannot be in the future.")
        if self.issue_date and self.expiry_date and self.expiry_date < self.issue_date:
            raise ValueError("Expiry date cannot be earlier than issue date.")
        return self


class DocumentVerificationRecordOutput(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    document_id: UUID
    reviewer_id: UUID | None
    verification_status: str
    rejection_reason: str | None
    reviewer_notes: str | None
    reviewed_at: datetime
    created_at: datetime


class CitizenDocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    document_type: str
    document_title: str
    original_filename: str
    mime_type: str
    file_size: int
    issuing_authority: str | None
    issue_date: date | None
    expiry_date: date | None
    description: str | None
    status: str
    is_expired: bool = False
    latest_rejection_reason: str | None = None
    uploaded_at: datetime
    updated_at: datetime


class CitizenDocumentDetailResponse(CitizenDocumentResponse):
    verification_history: list[DocumentVerificationRecordOutput] = Field(default_factory=list)


class CitizenDocumentListResponse(BaseModel):
    items: list[CitizenDocumentResponse]
    summary: dict[str, int]

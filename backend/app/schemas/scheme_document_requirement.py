from datetime import datetime
from urllib.parse import urlparse
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.citizen_document import DocumentTypeEnum


class SchemeDocumentRequirementCreateRequest(BaseModel):
    scheme_id: UUID
    document_type: DocumentTypeEnum
    document_name: str = Field(..., min_length=2, max_length=200)
    description: str | None = Field(default=None, max_length=1000)
    is_mandatory: bool = True
    accepted_formats: list[str] = Field(default_factory=lambda: ["pdf", "jpg", "jpeg", "png"])
    maximum_file_size: int = Field(default=5 * 1024 * 1024, ge=1024, le=25 * 1024 * 1024)
    validity_required: bool = False
    official_source_url: str | None = Field(default=None, max_length=1000)
    instructions: str | None = Field(default=None, max_length=1000)

    @field_validator("accepted_formats")
    @classmethod
    def normalize_formats(cls, value: list[str]) -> list[str]:
        cleaned = [f.strip().lower().lstrip(".") for f in value if f and f.strip()]
        if not cleaned:
            raise ValueError("At least one accepted file format is required.")
        return list(dict.fromkeys(cleaned))

    @field_validator("official_source_url")
    @classmethod
    def check_url(cls, value: str | None) -> str | None:
        if not value or not value.strip():
            return None
        parsed = urlparse(value.strip())
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("official_source_url must be a valid http/https URL.")
        return value.strip()


class SchemeDocumentRequirementUpdateRequest(BaseModel):
    document_type: DocumentTypeEnum | None = None
    document_name: str | None = Field(default=None, min_length=2, max_length=200)
    description: str | None = Field(default=None, max_length=1000)
    is_mandatory: bool | None = None
    accepted_formats: list[str] | None = None
    maximum_file_size: int | None = Field(default=None, ge=1024, le=25 * 1024 * 1024)
    validity_required: bool | None = None
    official_source_url: str | None = Field(default=None, max_length=1000)
    instructions: str | None = Field(default=None, max_length=1000)


class SchemeDocumentRequirementResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    scheme_id: UUID
    document_type: str
    document_name: str
    description: str | None
    is_mandatory: bool
    accepted_formats: list[str]
    maximum_file_size: int
    validity_required: bool
    official_source_url: str | None
    last_verified_at: datetime | None
    instructions: str | None
    created_at: datetime
    updated_at: datetime


class ChecklistItemResponse(BaseModel):
    requirement: SchemeDocumentRequirementResponse
    status: str
    is_satisfied: bool
    is_missing: bool
    matched_document_id: UUID | None = None
    matched_document_title: str | None = None
    matched_document_expiry: str | None = None
    rejection_reason: str | None = None


class SchemeDocumentCompletionResponse(BaseModel):
    scheme_id: UUID
    scheme_name: str
    mandatory_total: int
    mandatory_verified: int
    mandatory_uploaded: int
    mandatory_missing: int
    optional_total: int
    optional_verified: int
    uploaded_count: int
    verified_count: int
    completion_percentage: int


class SchemeDocumentChecklistResponse(BaseModel):
    scheme_id: UUID
    scheme_name: str
    mandatory_documents: list[ChecklistItemResponse]
    optional_documents: list[ChecklistItemResponse]
    completion: SchemeDocumentCompletionResponse

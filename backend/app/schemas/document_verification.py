from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class DocumentApproveRequest(BaseModel):
    reviewer_notes: str | None = Field(default=None, max_length=1000)

    @field_validator("reviewer_notes")
    @classmethod
    def clean_notes(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class DocumentRejectRequest(BaseModel):
    rejection_reason: str = Field(..., min_length=5, max_length=1000)
    reviewer_notes: str | None = Field(default=None, max_length=1000)
    needs_replacement: bool = False

    @field_validator("rejection_reason")
    @classmethod
    def clean_reason(cls, value: str) -> str:
        cleaned = " ".join(value.strip().split())
        if len(cleaned) < 5:
            raise ValueError("Rejection reason must be at least 5 characters.")
        return cleaned

    @field_validator("reviewer_notes")
    @classmethod
    def clean_notes(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class AdminPendingDocumentItem(BaseModel):
    id: UUID
    user_id: UUID
    citizen_name: str
    document_type: str
    document_title: str
    original_filename: str
    mime_type: str
    file_size: int
    issuing_authority: str | None
    issue_date: str | None
    expiry_date: str | None
    status: str
    uploaded_at: datetime

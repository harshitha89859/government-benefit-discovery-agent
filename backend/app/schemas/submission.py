from datetime import datetime, timezone
from enum import Enum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ReadinessStatusEnum(str, Enum):
    READY_FOR_SUBMISSION = "READY_FOR_SUBMISSION"
    INCOMPLETE_APPLICATION = "INCOMPLETE_APPLICATION"
    MISSING_REQUIRED_DOCUMENTS = "MISSING_REQUIRED_DOCUMENTS"
    PENDING_DOCUMENT_VERIFICATION = "PENDING_DOCUMENT_VERIFICATION"
    NEEDS_REVIEW = "NEEDS_REVIEW"


class SubmissionConfirmationSourceEnum(str, Enum):
    CITIZEN_REPORTED = "CITIZEN_REPORTED"
    OFFICIAL_API = "OFFICIAL_API"


class ReadyApplicationItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    application_id: UUID
    scheme_id: UUID
    scheme_name: str
    department: str
    form_name: str
    application_status: str
    completion_percentage: int
    citizen_acknowledged: bool
    readiness_status: str
    has_submission_record: bool = False
    submitted_reference_number: str | None = None
    updated_at: datetime


class ReadinessDocumentItem(BaseModel):
    document_name: str
    document_type: str
    is_mandatory: bool
    status: str
    is_satisfied: bool
    is_missing: bool
    matched_document_title: str | None = None


class ApplicationReadinessResponse(BaseModel):
    application_id: UUID
    scheme_id: UUID
    scheme_name: str
    department: str
    application_status: str
    readiness_status: str
    readiness_label: str
    can_proceed_to_portal: bool
    is_application_confirmed: bool
    all_mandatory_fields_complete: bool
    missing_required_fields: list[dict[str, str]] = Field(default_factory=list)
    field_errors: dict[str, str] = Field(default_factory=dict)
    mandatory_docs_total: int = 0
    mandatory_docs_uploaded: int = 0
    mandatory_docs_verified: int = 0
    mandatory_docs_missing: int = 0
    document_items: list[ReadinessDocumentItem] = Field(default_factory=list)
    blockers: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    disclaimer: str = (
        "Readiness checks confirm prepared application fields and documents only. "
        "They do not guarantee scheme eligibility or official government approval."
    )


class OfficialPortalInfoResponse(BaseModel):
    application_id: UUID
    scheme_id: UUID
    scheme_name: str
    department: str
    portal_available: bool
    portal_name: str
    portal_url: str | None = None
    application_instructions: str
    scheme_verification_status: str
    required_documents: list[str] = Field(default_factory=list)
    unavailable_message: str | None = None


class AdminPortalUpdateRequest(BaseModel):
    official_url: str = Field(..., min_length=8, max_length=500)
    application_procedure: str | None = Field(default=None, max_length=4000)

    @field_validator("official_url")
    @classmethod
    def validate_official_url(cls, value: str) -> str:
        cleaned = value.strip()
        if not (cleaned.startswith("https://") or cleaned.startswith("http://")):
            raise ValueError("Official URL must start with https:// or http://")
        return cleaned


class SubmissionRecordResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    application_id: UUID
    citizen_id: UUID
    scheme_id: UUID
    scheme_name: str
    department: str
    portal_name: str
    portal_url: str | None = None
    reference_number: str
    submission_date: datetime
    acknowledgement_file_id: UUID | None = None
    acknowledgement_filename: str | None = None
    submission_notes: str | None = None
    submission_recorded_at: datetime
    confirmation_source: str
    confirmation_label: str = "Citizen-Reported Submission"
    created_at: datetime
    updated_at: datetime


def validate_submission_fields(
    *,
    reference_number: str,
    submission_date: datetime,
    portal_name: str,
    submission_notes: str | None = None,
) -> tuple[str, datetime, str, str | None]:
    clean_ref = " ".join((reference_number or "").strip().split())
    if len(clean_ref) < 3 or len(clean_ref) > 120:
        raise ValueError("Application reference number must be between 3 and 120 characters.")

    clean_portal = " ".join((portal_name or "").strip().split())
    if len(clean_portal) < 2 or len(clean_portal) > 200:
        raise ValueError("Official portal name must be between 2 and 200 characters.")

    ref_dt = (
        submission_date
        if submission_date.tzinfo is not None
        else submission_date.replace(tzinfo=timezone.utc)
    )
    if ref_dt > datetime.now(timezone.utc):
        raise ValueError("Submission date cannot be in the future.")

    clean_notes = " ".join(submission_notes.strip().split()) if submission_notes else None
    if clean_notes and len(clean_notes) > 2000:
        raise ValueError("Submission notes must not exceed 2000 characters.")

    return clean_ref, ref_dt, clean_portal, clean_notes

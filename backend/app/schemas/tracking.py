from datetime import datetime, timezone
from enum import Enum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class TrackingStatusEnum(str, Enum):
    SUBMITTED = "SUBMITTED"
    UNDER_REVIEW = "UNDER_REVIEW"
    DOCUMENT_VERIFICATION = "DOCUMENT_VERIFICATION"
    ADDITIONAL_INFORMATION_REQUIRED = "ADDITIONAL_INFORMATION_REQUIRED"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    ON_HOLD = "ON_HOLD"
    COMPLETED = "COMPLETED"


class TrackingSourceEnum(str, Enum):
    OFFICIAL_API = "OFFICIAL_API"
    ADMIN_VERIFIED = "ADMIN_VERIFIED"
    CITIZEN_REPORTED = "CITIZEN_REPORTED"
    DOCUMENT_VERIFICATION = "DOCUMENT_VERIFICATION"


class TrackingVerificationEnum(str, Enum):
    OFFICIAL_VERIFIED = "OFFICIAL_VERIFIED"
    ADMIN_VERIFIED = "ADMIN_VERIFIED"
    CITIZEN_REPORTED = "CITIZEN_REPORTED"


TRACKING_STATUS_DESCRIPTIONS: dict[str, str] = {
    TrackingStatusEnum.SUBMITTED.value: "Application has been submitted or recorded with an official portal reference.",
    TrackingStatusEnum.UNDER_REVIEW.value: "Application is currently under review by the concerned department.",
    TrackingStatusEnum.DOCUMENT_VERIFICATION.value: "Uploaded documents and supporting records are undergoing verification.",
    TrackingStatusEnum.ADDITIONAL_INFORMATION_REQUIRED.value: "The reviewing authority has requested additional documents or clarification.",
    TrackingStatusEnum.APPROVED.value: "Application has been marked approved based on recorded portal or administrator evidence.",
    TrackingStatusEnum.REJECTED.value: "Application was marked rejected. Check status notes or official portal remarks.",
    TrackingStatusEnum.ON_HOLD.value: "Processing is temporarily paused pending verification or administrative review.",
    TrackingStatusEnum.COMPLETED.value: "Application lifecycle and benefit disbursement/fulfillment have completed.",
}

ACTIVE_TRACKING_STATUSES = {
    TrackingStatusEnum.SUBMITTED.value,
    TrackingStatusEnum.UNDER_REVIEW.value,
    TrackingStatusEnum.DOCUMENT_VERIFICATION.value,
    TrackingStatusEnum.ADDITIONAL_INFORMATION_REQUIRED.value,
    TrackingStatusEnum.ON_HOLD.value,
}

# Allowed transitions (same-status allowed when recording new timeline notes/updates)
ALLOWED_STATUS_TRANSITIONS: dict[str, set[str]] = {
    TrackingStatusEnum.SUBMITTED.value: {
        TrackingStatusEnum.SUBMITTED.value,
        TrackingStatusEnum.UNDER_REVIEW.value,
        TrackingStatusEnum.DOCUMENT_VERIFICATION.value,
        TrackingStatusEnum.ADDITIONAL_INFORMATION_REQUIRED.value,
        TrackingStatusEnum.ON_HOLD.value,
        TrackingStatusEnum.APPROVED.value,
        TrackingStatusEnum.REJECTED.value,
    },
    TrackingStatusEnum.UNDER_REVIEW.value: {
        TrackingStatusEnum.UNDER_REVIEW.value,
        TrackingStatusEnum.DOCUMENT_VERIFICATION.value,
        TrackingStatusEnum.ADDITIONAL_INFORMATION_REQUIRED.value,
        TrackingStatusEnum.ON_HOLD.value,
        TrackingStatusEnum.APPROVED.value,
        TrackingStatusEnum.REJECTED.value,
        TrackingStatusEnum.COMPLETED.value,
    },
    TrackingStatusEnum.DOCUMENT_VERIFICATION.value: {
        TrackingStatusEnum.DOCUMENT_VERIFICATION.value,
        TrackingStatusEnum.UNDER_REVIEW.value,
        TrackingStatusEnum.ADDITIONAL_INFORMATION_REQUIRED.value,
        TrackingStatusEnum.ON_HOLD.value,
        TrackingStatusEnum.APPROVED.value,
        TrackingStatusEnum.REJECTED.value,
    },
    TrackingStatusEnum.ADDITIONAL_INFORMATION_REQUIRED.value: {
        TrackingStatusEnum.ADDITIONAL_INFORMATION_REQUIRED.value,
        TrackingStatusEnum.DOCUMENT_VERIFICATION.value,
        TrackingStatusEnum.UNDER_REVIEW.value,
        TrackingStatusEnum.ON_HOLD.value,
        TrackingStatusEnum.APPROVED.value,
        TrackingStatusEnum.REJECTED.value,
    },
    TrackingStatusEnum.ON_HOLD.value: {
        TrackingStatusEnum.ON_HOLD.value,
        TrackingStatusEnum.UNDER_REVIEW.value,
        TrackingStatusEnum.DOCUMENT_VERIFICATION.value,
        TrackingStatusEnum.ADDITIONAL_INFORMATION_REQUIRED.value,
        TrackingStatusEnum.APPROVED.value,
        TrackingStatusEnum.REJECTED.value,
    },
    TrackingStatusEnum.APPROVED.value: {
        TrackingStatusEnum.APPROVED.value,
        TrackingStatusEnum.COMPLETED.value,
        TrackingStatusEnum.ON_HOLD.value,
    },
    TrackingStatusEnum.REJECTED.value: {
        TrackingStatusEnum.REJECTED.value,
        TrackingStatusEnum.UNDER_REVIEW.value,
    },
    TrackingStatusEnum.COMPLETED.value: {
        TrackingStatusEnum.COMPLETED.value,
    },
}


class AdditionalInfoRequestData(BaseModel):
    instructions: str | None = None
    requested_document: str | None = None
    requested_at: datetime | None = None
    action_completed: bool = False
    action_notes: str | None = None
    completed_at: datetime | None = None


class StartTrackingRequest(BaseModel):
    tracking_reference: str = Field(..., min_length=3, max_length=120)
    submission_date: datetime | None = None
    status_description: str | None = Field(default=None, max_length=1000)

    @field_validator("tracking_reference")
    @classmethod
    def clean_ref(cls, value: str) -> str:
        cleaned = " ".join(value.strip().split())
        if len(cleaned) < 3:
            raise ValueError("Application reference number must be at least 3 characters.")
        return cleaned

    @field_validator("submission_date")
    @classmethod
    def check_submission_date(cls, value: datetime | None) -> datetime | None:
        if value is not None:
            ref = value if value.tzinfo else value.replace(tzinfo=timezone.utc)
            if ref > datetime.now(timezone.utc):
                raise ValueError("Submission date cannot be in the future.")
        return value


class ManualStatusUpdateRequest(BaseModel):
    new_status: TrackingStatusEnum
    update_date: datetime | None = None
    description: str = Field(..., min_length=3, max_length=1000)
    requested_document: str | None = Field(default=None, max_length=200)

    @field_validator("description")
    @classmethod
    def clean_desc(cls, value: str) -> str:
        cleaned = " ".join(value.strip().split())
        if len(cleaned) < 3:
            raise ValueError("Status description must be at least 3 characters.")
        return cleaned

    @field_validator("update_date")
    @classmethod
    def check_update_date(cls, value: datetime | None) -> datetime | None:
        if value is not None:
            ref = value if value.tzinfo else value.replace(tzinfo=timezone.utc)
            if ref > datetime.now(timezone.utc):
                raise ValueError("Update date cannot be in the future.")
        return value


class AdditionalInfoActionRequest(BaseModel):
    action_notes: str = Field(..., min_length=3, max_length=1000)

    @field_validator("action_notes")
    @classmethod
    def clean_notes(cls, value: str) -> str:
        cleaned = " ".join(value.strip().split())
        if len(cleaned) < 3:
            raise ValueError("Action details must be at least 3 characters.")
        return cleaned


class AdminTrackingStatusUpdateRequest(BaseModel):
    new_status: TrackingStatusEnum
    description: str = Field(..., min_length=3, max_length=1000)
    tracking_reference: str | None = Field(default=None, max_length=120)
    requested_document: str | None = Field(default=None, max_length=200)
    instructions: str | None = Field(default=None, max_length=1000)

    @field_validator("description")
    @classmethod
    def clean_admin_desc(cls, value: str) -> str:
        cleaned = " ".join(value.strip().split())
        if len(cleaned) < 3:
            raise ValueError("Administrator status description must be at least 3 characters.")
        return cleaned


class TrackingTimelineEntry(BaseModel):
    id: str
    event_title: str
    description: str | None = None
    previous_status: str | None = None
    new_status: str
    update_source: str
    verification_status: str
    timestamp: datetime


class RelatedDocumentItem(BaseModel):
    document_id: UUID
    document_title: str
    document_type: str
    status: str
    updated_at: datetime


class TrackedApplicationSummaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    application_id: UUID
    scheme_id: UUID
    scheme_name: str
    department: str | None = None
    tracking_reference: str | None = None
    submission_date: datetime | None = None
    current_status: str
    status_meaning: str
    tracking_source: str
    verification_status: str
    status_description: str | None = None
    last_checked_at: datetime | None = None
    last_successful_sync_at: datetime | None = None
    updated_at: datetime
    citizen_name: str | None = None


class TrackedApplicationDetailResponse(TrackedApplicationSummaryResponse):
    official_url: str | None = None
    additional_info_request: AdditionalInfoRequestData | None = None
    last_sync_error: str | None = None
    related_documents: list[RelatedDocumentItem] = Field(default_factory=list)
    verification_disclaimer: str = (
        "Citizen-reported updates reflect details entered manually by you and are NOT "
        "official government confirmations. Official Portal API or Administrator-verified "
        "records are labeled distinctly."
    )


class TrackedApplicationListResponse(BaseModel):
    items: list[TrackedApplicationSummaryResponse] = Field(default_factory=list)
    total: int = 0
    counts_by_status: dict[str, int] = Field(default_factory=dict)


class OfficialSyncResponse(BaseModel):
    application_id: UUID
    synced: bool
    message: str
    current_status: str
    verification_status: str
    last_checked_at: datetime
    last_successful_sync_at: datetime | None = None


class ApplicationTimelineResponse(BaseModel):
    application_id: UUID
    scheme_name: str
    tracking_reference: str | None = None
    entries: list[TrackingTimelineEntry] = Field(default_factory=list)


class TrackingStatusSnapshotResponse(BaseModel):
    application_id: UUID
    tracking_reference: str | None = None
    current_status: str
    status_meaning: str
    tracking_source: str
    verification_status: str
    status_description: str | None = None
    last_checked_at: datetime | None = None
    last_successful_sync_at: datetime | None = None
    updated_at: datetime

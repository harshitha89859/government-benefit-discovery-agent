from datetime import datetime
from enum import Enum
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

APPLICATION_PREPARATION_DISCLAIMER = (
    "You are responsible for reviewing and verifying all auto-filled and manually entered details. "
    "Confirming here marks your application as ready in your preparation workspace and does NOT submit "
    "it to any government portal."
)


class ApplicationStatusEnum(str, Enum):
    DRAFT = "DRAFT"
    IN_PROGRESS = "IN_PROGRESS"
    READY_FOR_REVIEW = "READY_FOR_REVIEW"
    CONFIRMED = "CONFIRMED"


class FormFieldTypeEnum(str, Enum):
    TEXT = "text"
    NUMBER = "number"
    DATE = "date"
    DROPDOWN = "dropdown"
    RADIO = "radio"
    CHECKBOX = "checkbox"
    ADDRESS = "address"


class FieldProvenanceSourceEnum(str, Enum):
    CITIZEN_PROFILE = "citizen_profile"
    CONFIRMED_OCR = "confirmed_ocr"
    EDITED_FROM_PROFILE = "edited_from_profile"
    EDITED_FROM_OCR = "edited_from_ocr"
    MANUAL = "manual"
    EMPTY = "empty"


class FormSectionSchema(BaseModel):
    key: str
    title: str
    description: str | None = None
    order: int = 0


class FormFieldDefinitionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    section_key: str
    field_key: str
    field_label: str
    field_type: str
    is_required: bool
    description: str | None = None
    instructions: str | None = None
    options: list[Any] | None = None
    profile_mapping_key: str | None = None
    ocr_mapping_key: str | None = None
    ocr_document_type: str | None = None
    validation_rules: dict[str, Any] | None = None
    display_order: int


class SchemeFormSummaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    scheme_id: UUID
    scheme_name: str
    scheme_code: str | None = None
    category: str
    department: str
    form_name: str
    form_description: str | None = None
    total_fields: int = 0
    form_version: int = 1


class SchemeApplicationFormResponse(SchemeFormSummaryResponse):
    sections: list[FormSectionSchema] = Field(default_factory=list)
    fields: list[FormFieldDefinitionResponse] = Field(default_factory=list)


class ApplicationStartRequest(BaseModel):
    reuse_existing_draft: bool = True


class ApplicationDraftSaveRequest(BaseModel):
    field_values: dict[str, Any] = Field(default_factory=dict)
    save_as_status: ApplicationStatusEnum | None = None

    @field_validator("save_as_status")
    @classmethod
    def prevent_confirmed_via_draft(
        cls, value: ApplicationStatusEnum | None
    ) -> ApplicationStatusEnum | None:
        if value == ApplicationStatusEnum.CONFIRMED:
            raise ValueError(
                "Use the confirmation endpoint with explicit responsibility acknowledgement to set CONFIRMED."
            )
        return value


class ApplicationConfirmRequest(BaseModel):
    field_values: dict[str, Any] | None = None
    acknowledge_responsibility: bool = True

    @field_validator("acknowledge_responsibility")
    @classmethod
    def must_acknowledge(cls, value: bool) -> bool:
        if not value:
            raise ValueError(
                "You must acknowledge responsibility for checking the entered details before confirming."
            )
        return value


class ApplicationValidationSummary(BaseModel):
    is_valid: bool = False
    missing_required_fields: list[dict[str, str]] = Field(default_factory=list)
    field_errors: dict[str, str] = Field(default_factory=dict)
    completion_percentage: int = 0
    completed_required_count: int = 0
    total_required_count: int = 0
    completed_total_count: int = 0
    total_fields_count: int = 0


class CitizenApplicationSummaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    scheme_id: UUID
    scheme_name: str
    form_name: str
    status: str
    completion_percentage: int
    citizen_acknowledged: bool
    confirmed_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class CitizenApplicationDetailResponse(CitizenApplicationSummaryResponse):
    form: SchemeApplicationFormResponse
    field_values: dict[str, Any] = Field(default_factory=dict)
    field_sources: dict[str, Any] = Field(default_factory=dict)
    validation_summary: ApplicationValidationSummary = Field(
        default_factory=ApplicationValidationSummary
    )
    autofill_stats: dict[str, int] = Field(default_factory=dict)
    disclaimer: str = APPLICATION_PREPARATION_DISCLAIMER


class CitizenApplicationListResponse(BaseModel):
    items: list[CitizenApplicationSummaryResponse] = Field(default_factory=list)
    total: int = 0


class PreviewFieldItem(BaseModel):
    field_key: str
    field_label: str
    field_type: str
    is_required: bool
    value: Any = None
    source: str
    source_label: str
    validation_error: str | None = None
    is_missing_required: bool = False


class PreviewSectionGroup(BaseModel):
    section_key: str
    section_title: str
    fields: list[PreviewFieldItem] = Field(default_factory=list)


class PreviewDocumentReference(BaseModel):
    requirement_name: str
    is_mandatory: bool
    status: str
    matched_document_title: str | None = None


class ApplicationPreviewResponse(BaseModel):
    application_id: UUID
    scheme_id: UUID
    scheme_name: str
    department: str
    official_url: str | None = None
    status: str
    citizen_name: str
    citizen_email: str
    completion_percentage: int
    is_ready_to_confirm: bool
    sections: list[PreviewSectionGroup] = Field(default_factory=list)
    missing_required_fields: list[dict[str, str]] = Field(default_factory=list)
    field_errors: dict[str, str] = Field(default_factory=dict)
    document_references: list[PreviewDocumentReference] = Field(default_factory=list)
    citizen_acknowledged: bool = False
    confirmed_at: datetime | None = None
    disclaimer: str = APPLICATION_PREPARATION_DISCLAIMER
